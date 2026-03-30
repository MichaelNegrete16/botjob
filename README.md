# Job Hunter Bot

Bot de Telegram que busca ofertas de trabajo remoto en tiempo real desde multiples plataformas y te notifica directamente en tu chat.

## Que hace

- Busca ofertas en **7 plataformas** simultaneamente: WeWorkRemotely, Remotive, RemoteOK, Torre.ai, LinkedIn, Himalayas y GetOnBoard
- Soporta **10 areas profesionales**: Desarrollo, Diseno, Marketing, Data, DevOps, Product, Redaccion, Soporte, Ventas y custom
- **Filtra por habilidades** especificas que el usuario selecciona
- Detecta si las ofertas de LinkedIn son **Easy Apply** o link externo
- **Detecta spam** automaticamente y permite reportar/bloquear empresas
- **Alertas automaticas** configurables (cada 1h, 3h, 6h o 12h)
- **Chat con IA** (Groq/Llama) para responder preguntas sobre busqueda de empleo
- Permite subir **CV** para recomendaciones personalizadas con IA

## Comandos del bot

| Comando | Descripcion |
|---|---|
| `/start` | Iniciar y configurar el bot |
| `/buscar` | Buscar ofertas ahora |
| `/paginas` | Elegir en que plataformas buscar |
| `/skills` | Cambiar habilidades/tecnologias |
| `/filtros` | Configurar nivel y salario |
| `/cv` | Subir hoja de vida |
| `/miperfil` | Ver configuracion actual |
| `/alertas` | Activar notificaciones automaticas |
| `/reset` | Borrar tus datos |
| `/reset all` | (Solo admin) Borrar datos de todos |

## Requisitos

- Python 3.10+
- Un bot de Telegram (token de [@BotFather](https://t.me/BotFather))
- (Opcional) API key de [Groq](https://console.groq.com/) para el chat con IA

## Instalacion local

### 1. Clonar el repo

```bash
git clone https://github.com/MichaelNegrete16/botjob.git
cd botjob
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
pip install "python-telegram-bot[job-queue]"
```

### 3. Crear el bot en Telegram

1. Abre Telegram y busca `@BotFather`
2. Envia `/newbot`
3. Dale un nombre y un username
4. Copia el **token** que te da

### 4. Obtener tu Chat ID (para ser admin)

1. Enviale cualquier mensaje a tu bot nuevo
2. Abre en el navegador: `https://api.telegram.org/bot<TU_TOKEN>/getUpdates`
3. Busca `"chat":{"id": 123456}` — ese numero es tu Chat ID

### 5. Configurar variables de entorno

Copia el archivo de ejemplo y edita con tus datos:

```bash
cp .env.example .env
```

Edita `.env`:

```env
TELEGRAM_BOT_TOKEN=123456:ABC-DEF-tu-token-aqui
TELEGRAM_CHAT_ID=tu_chat_id
ADMIN_CHAT_ID=tu_chat_id
GROQ_API_KEY=gsk_tu_api_key_de_groq
```

| Variable | Requerida | Descripcion |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Si | Token del bot de BotFather |
| `TELEGRAM_CHAT_ID` | No | Tu chat ID (referencia) |
| `ADMIN_CHAT_ID` | Si | Chat ID del admin (para `/reset all`) |
| `GROQ_API_KEY` | No | API key de Groq para chat con IA |

### 6. Ejecutar

```bash
python bot.py
```

El bot arranca y queda escuchando mensajes. Enviale `/start` en Telegram para comenzar.

## Deploy en Render (gratis)

### 1. Sube el codigo a GitHub

Si aun no lo has hecho:

```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/tu-usuario/botjob.git
git push -u origin main
```

### 2. Crear servicio en Render

1. Ve a [render.com](https://render.com) y crea una cuenta
2. Click en **New > Web Service**
3. Conecta tu repo de GitHub
4. Configura:
   - **Name**: `job-hunter-bot`
   - **Runtime**: `Docker`
   - **Instance Type**: `Free`
5. En **Environment Variables** agrega:
   - `TELEGRAM_BOT_TOKEN` = tu token
   - `ADMIN_CHAT_ID` = tu chat ID
   - `GROQ_API_KEY` = tu API key de Groq (opcional)
6. Click en **Create Web Service**

El bot se deploya automaticamente y queda corriendo 24/7.

### Nota sobre el free tier de Render

El plan gratuito de Render suspende el servicio despues de 15 minutos sin trafico HTTP. Como este bot usa polling (no webhooks), puede suspenderse. Para evitarlo puedes:

- Usar un servicio como [UptimeRobot](https://uptimerobot.com/) para hacer ping cada 5 minutos
- O cambiar a **Background Worker** en Render (tambien gratis, no se suspende)

Para usar Background Worker, en Render selecciona **New > Background Worker** en vez de Web Service.

## Estructura del proyecto

```
botjob/
  bot.py          # Bot principal de Telegram (handlers, callbacks, IA)
  scrapers.py     # Scrapers de las 7 plataformas de empleo
  config.py       # Configuracion, areas, skills, manejo de usuarios
  requirements.txt
  Dockerfile      # Para deploy con Docker
  .env.example    # Template de variables de entorno
  .env            # (No se sube) Tus credenciales
  data/           # (No se sube) Datos de usuarios y jobs vistos
```

## Plataformas soportadas

| Plataforma | Tipo | Que busca |
|---|---|---|
| WeWorkRemotely | Scraping HTML | Ofertas por categoria |
| Remotive | API publica | Ofertas por categoria |
| RemoteOK | API publica | Ofertas por tag |
| Torre.ai | API publica | Ofertas por keyword (Colombia) |
| LinkedIn | Scraping HTML | Ofertas por keyword + pais + Easy Apply |
| Himalayas | API publica | Ofertas por categoria |
| GetOnBoard | API publica | Ofertas por keyword (LATAM) |
| Glassdoor | Deshabilitado | Bloquea scraping con captcha |

## Areas profesionales

- Desarrollo / Programacion
- Diseno UI/UX / Grafico
- Marketing / Community Manager
- Data / Analytics / BI
- DevOps / Cloud / SysAdmin
- Product Manager / Scrum
- Redaccion / Copywriting / SEO
- Soporte / Customer Success
- Ventas / Business Dev
- Otro (keywords personalizados)

## Anti-spam

El bot detecta y filtra automaticamente:

- Empresas conocidas por spam (Crossover, "Confidential", etc.)
- Ofertas con texto sospechoso ("earn money", "no experience needed")
- Empresas reportadas por la comunidad de usuarios

Ademas muestra warnings en ofertas sospechosas:
- Sin nombre de empresa
- Titulo en MAYUSCULAS
- Urgencia excesiva ("URGENT", "ASAP")

Los usuarios pueden bloquear empresas desde cada oferta con el boton "Spam".

## Licencia

MIT
