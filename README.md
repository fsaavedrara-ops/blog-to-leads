# blog-to-leads 📄✉️

Skill para **Claude Code** que genera un blog profesional en PDF con imágenes de IA y lo envía automáticamente por email a un lead.

## ¿Qué hace?

1. **Genera el contenido** del blog en español usando Claude (título, introducción, 3-4 secciones, conclusión y CTA)
2. **Crea imágenes** para cada sección usando [kie.ai](https://kie.ai) con el modelo Seedream v4 a resolución 2K
3. **Ensambla un PDF** profesional con portada, secciones con imagen + texto, CTA destacado y footer
4. **Envía el PDF** por email al lead usando Gmail SMTP

---

## Instalación

### 1. Copia la carpeta del skill

```bash
cp -r blog-to-leads ~/.claude/skills/blog-to-leads
```

### 2. Instala las dependencias de Python

```bash
pip3 install anthropic reportlab requests
```

### 3. Configura tus credenciales

Copia el archivo de ejemplo y rellena tus claves:

```bash
cp ~/.claude/skills/blog-to-leads/.env.example ~/.claude/skills/blog-to-leads/.env
```

Edita `.env` con tus datos:

```env
ANTHROPIC_API_KEY=sk-ant-...        # Tu API key de Anthropic
KIE_API_KEY=...                     # Tu API key de kie.ai
GMAIL_USER=tu@gmail.com             # Tu dirección de Gmail
GMAIL_PASS=xxxx xxxx xxxx xxxx      # App Password de Gmail (16 caracteres)
```

> **¿Cómo obtengo cada clave?**
> - **Anthropic API Key**: [console.anthropic.com](https://console.anthropic.com) → API Keys
> - **kie.ai API Key**: [kie.ai/api-key](https://kie.ai/api-key) después de crear cuenta
> - **Gmail App Password**: [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) → necesitas tener verificación en dos pasos activada

### 4. Carga las variables de entorno

Agrega esto a tu `~/.zshrc` o `~/.bashrc` para que estén siempre disponibles:

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
export KIE_API_KEY="..."
export GMAIL_USER="tu@gmail.com"
export GMAIL_PASS="xxxx xxxx xxxx xxxx"
```

Luego recarga tu terminal:
```bash
source ~/.zshrc
```

---

## Uso

Una vez instalado, desde **Claude Code** simplemente dile:

> *"genera un blog sobre inteligencia artificial y envíaselo a juan@empresa.com, su nombre es Juan"*

Claude detectará el skill automáticamente y ejecutará todo el flujo.

### Uso manual desde terminal

```bash
python3 ~/.claude/skills/blog-to-leads/scripts/generate_blog.py \
  --topic "El futuro de la inteligencia artificial en los negocios" \
  --email "lead@empresa.com" \
  --name "Juan García"
```

**Opciones disponibles:**

| Parámetro | Descripción | Requerido |
|-----------|-------------|-----------|
| `--topic` | Tema del blog | Sí (o `--content-json`) |
| `--email` | Email del lead destinatario | Sí |
| `--name` | Nombre del lead (personaliza el PDF y email) | No |
| `--output-dir` | Carpeta donde guardar el PDF (default: `.`) | No |
| `--no-send` | Solo genera el PDF sin enviar el email | No |
| `--content-json` | Ruta a un JSON con contenido pre-generado | No |

### Generar solo el PDF (sin enviar)

```bash
python3 ~/.claude/skills/blog-to-leads/scripts/generate_blog.py \
  --topic "Marketing digital para pequeñas empresas" \
  --email "lead@empresa.com" \
  --no-send \
  --output-dir ~/Desktop
```

### Usar contenido pre-generado

Si ya tienes el contenido del blog en un JSON (útil cuando no tienes `ANTHROPIC_API_KEY` en el entorno), puedes pasarlo directamente:

```bash
python3 ~/.claude/skills/blog-to-leads/scripts/generate_blog.py \
  --content-json /ruta/a/blog.json \
  --email "lead@empresa.com" \
  --name "María"
```

El JSON debe seguir esta estructura:

```json
{
  "title": "Título del blog",
  "introduction": "Párrafo de introducción...",
  "sections": [
    {
      "heading": "Título de sección",
      "body": "Contenido de la sección...",
      "image_prompt": "English prompt for image generation, photorealistic, detailed"
    }
  ],
  "conclusion": "Párrafo de conclusión...",
  "cta": "Llamada a la acción..."
}
```

---

## Personalización

### Cambiar el modelo de imágenes

En `scripts/generate_blog.py`, busca `create_image_task` y cambia el modelo:

```python
# Opciones disponibles en kie.ai:
"model": "bytedance/seedream-v4-text-to-image"  # Alta calidad (actual)
"model": "flux-2/pro-text-to-image"             # Rápido
"model": "google/imagen4"                        # Google Imagen 4
```

### Cambiar la resolución de las imágenes

```python
"image_resolution": "2K"   # Buena calidad (actual)
"image_resolution": "4K"   # Máxima calidad (más lento y costoso)
"image_resolution": "1K"   # Más rápido
```

### Cambiar colores del PDF

En `scripts/generate_blog.py`, busca la sección `Colores de marca`:

```python
COLOR_PRIMARY  = HexColor("#1A1A2E")   # Color principal (portada y headers)
COLOR_ACCENT   = HexColor("#E94560")   # Color de acento (líneas y CTA)
```

### Agregar tu logo a la portada

En la función `build_pdf`, dentro de la sección `# ── Portada ──`, agrega después del título:

```python
from reportlab.platypus import Image as RLImage
logo = RLImage("/ruta/a/tu/logo.png", width=4*cm, height=2*cm)
story.append(logo)
```

### Cambiar el idioma del blog

En la función `generate_blog_content`, modifica el prompt para que genere en el idioma que necesites:

```python
# Cambia "en español" por el idioma que prefieras
prompt = f"""...Crea un blog profesional en inglés sobre: "{topic}"..."""
```

---

## Estructura del proyecto

```
blog-to-leads/
├── SKILL.md              # Instrucciones del skill para Claude Code
├── README.md             # Este archivo
├── .env.example          # Plantilla de variables de entorno
└── scripts/
    └── generate_blog.py  # Script principal
```

---

## Requisitos

- Python 3.8+
- Claude Code instalado
- Cuenta en [kie.ai](https://kie.ai) con créditos
- Gmail con verificación en dos pasos y App Password generada
- API Key de Anthropic

---

## Licencia

MIT — úsalo, modifícalo y compártelo libremente.
