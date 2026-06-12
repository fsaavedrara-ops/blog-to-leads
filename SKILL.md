---
name: blog-to-leads
description: >
  Crea un blog profesional completo en PDF con imágenes generadas por IA y lo envía por email al lead.
  Úsalo cuando el usuario quiera generar un blog, crear contenido para leads, enviar newsletter en PDF,
  mandar un artículo por email, hacer marketing de contenidos, o preparar material para prospectos.
  También actívalo si el usuario dice "escríbele un blog a mi lead", "manda contenido a mi cliente",
  "crea un artículo y envíalo", o cualquier variación de generar + enviar contenido a contactos.
---

# blog-to-leads

Genera un blog profesional en español, lo ilustra con imágenes de IA (kie.ai / Flux-2), lo ensambla
en un PDF bien formateado y lo envía directamente al email del lead.

## Flujo de trabajo

1. **Recopilar datos** — antes de ejecutar, asegúrate de tener:
   - Tema del blog (obligatorio)
   - Email del lead (obligatorio)
   - Nombre del lead (opcional, personaliza el email y el PDF)

2. **Verificar dependencias** — ejecuta:
   ```bash
   pip install anthropic reportlab requests -q
   ```

3. **Ejecutar el script**:
   ```bash
   python ~/.claude/skills/blog-to-leads/scripts/generate_blog.py \
     --topic "TEMA DEL BLOG" \
     --email "email@lead.com" \
     --name "Nombre del Lead"
   ```

   Para generar el PDF sin enviar:
   ```bash
   python ~/.claude/skills/blog-to-leads/scripts/generate_blog.py \
     --topic "TEMA" --email "email@lead.com" --no-send
   ```

   Para guardar el PDF en un directorio específico:
   ```bash
   python ~/.claude/skills/blog-to-leads/scripts/generate_blog.py \
     --topic "TEMA" --email "email@lead.com" --output-dir ~/Desktop
   ```

## Lo que produce el script

- **Contenido** (via Claude claude-sonnet-4-6): título, introducción, 3 secciones con heading, conclusión y CTA
- **Imágenes** (via kie.ai Flux-2 Pro): una imagen 16:9 por sección, generada a partir de un prompt en inglés
- **PDF** (via reportlab): portada oscura con título, secciones con imagen + texto, CTA destacado, footer con email
- **Email** (via Gmail SMTP): asunto personalizado, cuerpo en español, PDF adjunto

## Comportamiento esperado

El script imprime progreso en tiempo real:
```
📝 Generando contenido del blog sobre: ...
✓ Blog generado: [título]
Generando imágenes con kie.ai...
  → Creando tarea imagen 1/3 ...
  → Esperando imagen 1/3 ...
  ✓ Imagen 1 descargada
📄 Construyendo PDF...
✓ PDF generado: ./blog_Titulo.pdf
📧 Enviando email a lead@email.com...
✓ Email enviado a lead@email.com
✅ ¡Listo! Blog guardado en: ./blog_Titulo.pdf
```

## Credenciales (pre-configuradas)

Las credenciales están en el script. Si el usuario necesita cambiarlas puede exportar:
```bash
export KIE_API_KEY="nueva_clave"
export GMAIL_USER="otro@gmail.com"
export GMAIL_PASS="nueva app password"
```

## Manejo de errores

- Si kie.ai falla, el PDF se genera sin imágenes (con aviso)
- Si el email falla, el PDF ya fue generado y se muestra su ruta
- Los archivos temporales de imágenes se limpian automáticamente

## Ejemplo de uso completo

El usuario dice: "genera un blog sobre inteligencia artificial en los negocios y envíaselo a juan@empresa.com, su nombre es Juan García"

Ejecutar:
```bash
pip install anthropic reportlab requests -q && \
python ~/.claude/skills/blog-to-leads/scripts/generate_blog.py \
  --topic "Inteligencia Artificial en los Negocios" \
  --email "juan@empresa.com" \
  --name "Juan García"
```
