#!/usr/bin/env python3
"""
blog-to-leads: Genera un blog profesional en PDF con imágenes y lo envía por email.
"""

import os
import sys
import json
import time
import smtplib
import tempfile
import requests
import argparse
from pathlib import Path
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
import anthropic

# ── Configuración ──────────────────────────────────────────────────────────────
KIE_API_KEY = os.environ.get("KIE_API_KEY", "")
GMAIL_USER  = os.environ.get("GMAIL_USER",  "")
GMAIL_PASS  = os.environ.get("GMAIL_PASS",  "")
CLAUDE_MODEL = "claude-sonnet-4-6"

# ── 1. Generar contenido del blog con Claude ───────────────────────────────────
def generate_blog_content(topic: str, lead_name: str) -> dict:
    client = anthropic.Anthropic()
    greeting = f"para {lead_name}" if lead_name else "para nuestros lectores"

    prompt = f"""Eres un experto en marketing de contenidos. Crea un blog profesional en español sobre: "{topic}".
El blog va dirigido {greeting}.

Devuelve ÚNICAMENTE un JSON válido con esta estructura exacta:
{{
  "title": "Título atractivo del blog",
  "introduction": "Párrafo de introducción (150-200 palabras)",
  "sections": [
    {{
      "heading": "Título de sección 1",
      "body": "Contenido de la sección (200-250 palabras)",
      "image_prompt": "Detailed English prompt for image generation (photorealistic, professional)"
    }},
    {{
      "heading": "Título de sección 2",
      "body": "Contenido de la sección (200-250 palabras)",
      "image_prompt": "Detailed English prompt for image generation (photorealistic, professional)"
    }},
    {{
      "heading": "Título de sección 3",
      "body": "Contenido de la sección (200-250 palabras)",
      "image_prompt": "Detailed English prompt for image generation (photorealistic, professional)"
    }}
  ],
  "conclusion": "Párrafo de conclusión (100-150 palabras)",
  "cta": "Llamada a la acción clara y directa (2-3 oraciones)"
}}"""

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = message.content[0].text.strip()
    # Extraer JSON si viene envuelto en markdown
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


# ── 2. Generar imágenes con kie.ai ─────────────────────────────────────────────
def create_image_task(prompt: str) -> str:
    resp = requests.post(
        "https://api.kie.ai/api/v1/jobs/createTask",
        headers={"Authorization": f"Bearer {KIE_API_KEY}", "Content-Type": "application/json"},
        json={
            "model": "bytedance/seedream-v4-text-to-image",
            "input": {
                "prompt": prompt,
                "image_size": "landscape_16_9",
                "image_resolution": "2K",
                "nsfw_checker": False
            }
        },
        timeout=30
    )
    resp.raise_for_status()
    data = resp.json()
    return data["data"]["taskId"]


def poll_image_task(task_id: str, max_wait: int = 300) -> str:
    """Espera hasta que la tarea termine y devuelve la URL de la imagen."""
    deadline = time.time() + max_wait
    while time.time() < deadline:
        resp = requests.get(
            f"https://api.kie.ai/api/v1/jobs/recordInfo?taskId={task_id}",
            headers={"Authorization": f"Bearer {KIE_API_KEY}"},
            timeout=15
        )
        resp.raise_for_status()
        info = resp.json().get("data", {})
        # kie.ai usa el campo "state" (no "status")
        state = info.get("state", "").lower()
        if state == "success":
            # La URL viene en resultJson como JSON string
            result_raw = info.get("resultJson", "{}")
            result = json.loads(result_raw) if isinstance(result_raw, str) else result_raw
            urls = result.get("resultUrls") or result.get("images") or []
            if urls:
                return urls[0]
        elif state in ("failed", "error"):
            raise RuntimeError(f"kie.ai task {task_id} falló: {info}")
        time.sleep(5)
    raise TimeoutError(f"kie.ai task {task_id} no terminó en {max_wait}s")


def download_image(url: str, dest: Path) -> Path:
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    dest.write_bytes(resp.content)
    return dest


def generate_section_images(sections: list, tmpdir: Path) -> list:
    """Lanza todas las tareas en paralelo y luego espera resultados."""
    print("Generando imágenes con kie.ai...")
    task_ids = []
    for i, section in enumerate(sections):
        print(f"  → Creando tarea imagen {i+1}/{len(sections)}: {section['heading']}")
        tid = create_image_task(section["image_prompt"])
        task_ids.append(tid)
        time.sleep(1)  # evitar rate limit

    image_paths = []
    for i, (section, tid) in enumerate(zip(sections, task_ids)):
        print(f"  → Esperando imagen {i+1}/{len(sections)}...")
        url = poll_image_task(tid)
        dest = tmpdir / f"image_{i}.jpg"
        download_image(url, dest)
        image_paths.append(dest)
        print(f"  ✓ Imagen {i+1} descargada")

    return image_paths


# ── 3. Crear PDF con reportlab ─────────────────────────────────────────────────
def build_pdf(blog: dict, image_paths: list, output_path: Path, lead_name: str):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib.colors import HexColor, white
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
        PageBreak, HRFlowable, Table, TableStyle
    )
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    # Colores de marca
    COLOR_PRIMARY   = HexColor("#1A1A2E")
    COLOR_ACCENT    = HexColor("#E94560")
    COLOR_LIGHT_BG  = HexColor("#F8F9FA")
    COLOR_TEXT      = HexColor("#333333")
    COLOR_SUBTEXT   = HexColor("#666666")

    W, H = A4
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=2*cm,
        rightMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2.5*cm,
    )

    styles = getSampleStyleSheet()

    style_cover_title = ParagraphStyle(
        "CoverTitle",
        fontSize=28, leading=34,
        textColor=white, fontName="Helvetica-Bold",
        alignment=TA_CENTER, spaceAfter=12
    )
    style_cover_sub = ParagraphStyle(
        "CoverSub",
        fontSize=13, leading=18,
        textColor=HexColor("#CCCCCC"), fontName="Helvetica",
        alignment=TA_CENTER
    )
    style_section_heading = ParagraphStyle(
        "SectionH",
        fontSize=16, leading=20,
        textColor=COLOR_PRIMARY, fontName="Helvetica-Bold",
        spaceBefore=16, spaceAfter=8
    )
    style_body = ParagraphStyle(
        "Body",
        fontSize=10.5, leading=16,
        textColor=COLOR_TEXT, fontName="Helvetica",
        alignment=TA_JUSTIFY, spaceAfter=8
    )
    style_cta = ParagraphStyle(
        "CTA",
        fontSize=11, leading=16,
        textColor=white, fontName="Helvetica-Bold",
        alignment=TA_CENTER
    )
    style_footer = ParagraphStyle(
        "Footer",
        fontSize=8, textColor=COLOR_SUBTEXT,
        fontName="Helvetica", alignment=TA_CENTER
    )

    story = []

    # ── Portada ──
    def cover_background(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(COLOR_PRIMARY)
        canvas.rect(0, 0, W, H, fill=True, stroke=False)
        canvas.setFillColor(COLOR_ACCENT)
        canvas.rect(0, H*0.35, W, H*0.04, fill=True, stroke=False)
        canvas.restoreState()

    story.append(Spacer(1, 4*cm))
    story.append(Paragraph(blog["title"], style_cover_title))
    story.append(Spacer(1, 0.5*cm))
    if lead_name:
        story.append(Paragraph(f"Preparado especialmente para {lead_name}", style_cover_sub))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("fsaavedra.ra@gmail.com", style_cover_sub))
    story.append(PageBreak())

    # ── Introducción ──
    story.append(Paragraph("Introducción", style_section_heading))
    story.append(HRFlowable(width="100%", thickness=2, color=COLOR_ACCENT, spaceAfter=10))
    story.append(Paragraph(blog["introduction"], style_body))
    story.append(Spacer(1, 0.5*cm))

    # ── Secciones con imágenes ──
    for i, (section, img_path) in enumerate(zip(blog["sections"], image_paths)):
        story.append(Paragraph(section["heading"], style_section_heading))
        story.append(HRFlowable(width="100%", thickness=1, color=COLOR_ACCENT, spaceAfter=8))

        if img_path and img_path.exists():
            img = RLImage(str(img_path), width=W - 4*cm, height=(W - 4*cm) * 9/16)
            story.append(img)
            story.append(Spacer(1, 0.4*cm))

        story.append(Paragraph(section["body"], style_body))
        story.append(Spacer(1, 0.4*cm))

    # ── Conclusión ──
    story.append(Paragraph("Conclusión", style_section_heading))
    story.append(HRFlowable(width="100%", thickness=2, color=COLOR_ACCENT, spaceAfter=10))
    story.append(Paragraph(blog["conclusion"], style_body))
    story.append(Spacer(1, 1*cm))

    # ── CTA ──
    cta_table = Table(
        [[Paragraph(blog["cta"], style_cta)]],
        colWidths=[W - 4*cm],
    )
    cta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), COLOR_ACCENT),
        ("ROUNDEDCORNERS", [8]),
        ("TOPPADDING",    (0, 0), (-1, -1), 16),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 16),
        ("LEFTPADDING",   (0, 0), (-1, -1), 20),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 20),
    ]))
    story.append(cta_table)

    def add_footer(canvas, doc):
        canvas.saveState()
        if doc.page > 1:
            canvas.setFillColor(COLOR_SUBTEXT)
            canvas.setFont("Helvetica", 8)
            canvas.drawCentredString(W/2, 1.2*cm, f"© 2026 · {GMAIL_USER} · Página {doc.page - 1}")
        else:
            cover_background(canvas, doc)
        canvas.restoreState()

    doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
    print(f"✓ PDF generado: {output_path}")


# ── 4. Enviar email con Gmail SMTP ─────────────────────────────────────────────
def send_email(to_email: str, lead_name: str, topic: str, pdf_path: Path):
    greeting = lead_name if lead_name else "estimado/a lector/a"
    subject = f"[Blog exclusivo] {topic} — especialmente para ti"

    body = f"""Hola {greeting},

Espero que este mensaje te encuentre bien.

Te comparto un artículo que preparé especialmente para ti sobre: *{topic}*.

Encontrarás el blog completo en el PDF adjunto, con contenido detallado e imágenes ilustrativas que espero sean de gran valor para ti.

Si tienes alguna pregunta o quieres conversar sobre este tema, responde a este correo y con gusto lo hacemos.

¡Éxitos!

—————————————————
Fernando Saavedra
{GMAIL_USER}
"""

    msg = MIMEMultipart()
    msg["From"]    = GMAIL_USER
    msg["To"]      = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    with open(pdf_path, "rb") as f:
        part = MIMEApplication(f.read(), Name=pdf_path.name)
    part["Content-Disposition"] = f'attachment; filename="{pdf_path.name}"'
    msg.attach(part)

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.ehlo()
        server.starttls()
        server.login(GMAIL_USER, GMAIL_PASS)
        server.sendmail(GMAIL_USER, to_email, msg.as_string())

    print(f"✓ Email enviado a {to_email}")


# ── Main ───────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Genera blog PDF y lo envía por email")
    parser.add_argument("--topic",      default="",  help="Tema del blog")
    parser.add_argument("--email",      required=True, help="Email del lead")
    parser.add_argument("--name",       default="",    help="Nombre del lead (opcional)")
    parser.add_argument("--output-dir", default=".",   help="Directorio donde guardar el PDF")
    parser.add_argument("--no-send",    action="store_true", help="Solo genera el PDF, no envía")
    parser.add_argument("--content-json", default="", help="Ruta a JSON con contenido pre-generado")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        if args.content_json:
            print(f"📄 Cargando contenido desde: {args.content_json}")
            blog = json.loads(Path(args.content_json).read_text())
            print(f"✓ Blog cargado: {blog['title']}")
        else:
            if not args.topic:
                print("ERROR: Se requiere --topic o --content-json")
                sys.exit(1)
            print(f"📝 Generando contenido del blog sobre: {args.topic}")
            blog = generate_blog_content(args.topic, args.name)
            print(f"✓ Blog generado: {blog['title']}")

        try:
            image_paths = generate_section_images(blog["sections"], tmpdir)
        except Exception as e:
            print(f"⚠️  Error generando imágenes: {e}\nContinuando sin imágenes...")
            image_paths = [None] * len(blog["sections"])

        safe_title = "".join(c for c in blog["title"] if c.isalnum() or c in " -_")[:50]
        pdf_name   = f"blog_{safe_title.replace(' ', '_')}.pdf"
        pdf_path   = output_dir / pdf_name

        print("📄 Construyendo PDF...")
        build_pdf(blog, image_paths, pdf_path, args.name)

        if not args.no_send:
            print(f"📧 Enviando email a {args.email}...")
            send_email(args.email, args.name, args.topic, pdf_path)

    print(f"\n✅ ¡Listo! Blog guardado en: {pdf_path}")


if __name__ == "__main__":
    main()
