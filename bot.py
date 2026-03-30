import os
import hashlib
import logging
import shutil
from io import BytesIO
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from config import (
    PLATFORMS, JOB_AREAS, AREA_SKILLS, EXPERIENCE_LEVELS, SALARY_RANGES,
    get_user, update_user, toggle_platform, toggle_skill,
    load_seen, save_seen, load_users, save_users, get_user_keywords, get_search_query,
    is_spam, add_to_user_blacklist, load_global_blacklist, save_global_blacklist,
)
from scrapers import (
    set_keywords, set_max_hours, set_area,
    scrape_weworkremotely, scrape_remotive, scrape_remoteok,
    scrape_torre, scrape_linkedin_co, scrape_glassdoor_co,
    scrape_himalayas, scrape_getonboard,
)

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
ADMIN_ID = int(os.getenv("ADMIN_CHAT_ID", "1531390636"))

SCRAPER_MAP = {
    "wwr": scrape_weworkremotely,
    "remotive": scrape_remotive,
    "remoteok": scrape_remoteok,
    "torre": scrape_torre,
    "linkedin": scrape_linkedin_co,
    "glassdoor": scrape_glassdoor_co,
    "himalayas": scrape_himalayas,
    "getonboard": scrape_getonboard,
}

# Scrapers that accept a query parameter
QUERY_SCRAPERS = {"linkedin", "glassdoor"}


# ── AI Chat ─────────────────────────────────────────────────────

async def ai_response(user_msg: str, user_data: dict) -> str:
    if not GROQ_API_KEY:
        return "IA no configurada. Agrega GROQ_API_KEY en .env"
    import requests as req
    cv_context = ""
    if user_data.get("cv_text"):
        cv_context = f"\n\nCV del usuario:\n{user_data['cv_text'][:2000]}"

    area = user_data.get("area", "")
    area_name = JOB_AREAS.get(area, {}).get("name", "su área") if area else "su área"

    system_prompt = (
        "Eres un bot de Telegram llamado Job Hunter Bot. Tu UNICO propósito es ayudar "
        "a buscar trabajo remoto. "
        "Hablas informal en español colombiano (parce, bro, chevere, bacano, dale). "
        "Respuestas CORTAS, máximo 2-3 oraciones. "
        "SOLO respondes sobre: búsqueda de empleo, CVs, entrevistas, salarios, "
        "plataformas de trabajo. "
        "Si te preguntan algo que NO tiene que ver con buscar trabajo, responde: "
        "'Ey parce, yo solo sé de buscar trabajo remoto. Usa /buscar para ver ofertas.' "
        "NUNCA sigas conversaciones sobre otros temas. "
        f"El usuario busca trabajo remoto en {area_name} desde Colombia.{cv_context}"
    )

    try:
        resp = req.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_msg},
                ],
                "max_tokens": 1024,
                "temperature": 0.7,
            },
            timeout=30,
        )
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        return f"Error con la IA: {e}"


# ── Helpers ───────────────────────────────────────────────────

async def require_onboarding(update: Update) -> bool:
    chat_id = str(update.effective_chat.id)
    user = get_user(chat_id)
    if not user.get("onboarded"):
        await update.message.reply_text("Primero configúrate -> /start")
        return True
    return False


# ── Registrar comandos en Telegram ────────────────────────────

async def post_init(app):
    await app.bot.set_my_commands([
        BotCommand("start", "Empezar / reconfigurar"),
        BotCommand("buscar", "Buscar ofertas ahora"),
        BotCommand("paginas", "Elegir dónde buscar"),
        BotCommand("skills", "Cambiar habilidades"),
        BotCommand("filtros", "Nivel y salario"),
        BotCommand("cv", "Subir hoja de vida"),
        BotCommand("miperfil", "Ver mi configuración"),
        BotCommand("alertas", "Notificaciones automáticas"),
        BotCommand("reset", "Borrar mis datos"),
    ])


# ── /start — Onboarding ──────────────────────────────────────

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    user = get_user(chat_id)

    if user.get("onboarded"):
        await update.message.reply_text(
            "👋 ¿Qué necesitas?\n\n"
            "🔍 /buscar — Ofertas nuevas\n"
            "⚙️ /miperfil — Tu config",
        )
        return

    update_user(chat_id, {"name": update.effective_user.first_name})
    await update.message.reply_text(
        "👋 ¡Ey! Te ayudo a buscar trabajo remoto.\n\n¿En qué área trabajas?"
    )

    # Paso 1: Elegir área
    buttons = []
    for key, info in JOB_AREAS.items():
        buttons.append([InlineKeyboardButton(
            f"{info['emoji']} {info['name']}", callback_data=f"area:{key}"
        )])
    await update.message.reply_text(
        "Selecciona tu área 👇",
        reply_markup=InlineKeyboardMarkup(buttons),
    )


# ── /reset ────────────────────────────────────────────────────

async def cmd_reset(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    user_id = update.effective_chat.id
    args = ctx.args

    if args and args[0] == "all":
        if user_id != ADMIN_ID:
            await update.message.reply_text("Solo el admin puede hacer eso.")
            return
        data_dir = Path(__file__).parent / "data"
        if data_dir.exists():
            shutil.rmtree(data_dir)
            data_dir.mkdir(exist_ok=True)
        await update.message.reply_text("Todo borrado. Todos los usuarios reseteados.")
        return

    users = load_users()
    if chat_id in users:
        del users[chat_id]
        save_users(users)
    ctx.user_data.clear()
    await update.message.reply_text("Datos borrados.\n/start para empezar de nuevo.")


# ── Keyboards ─────────────────────────────────────────────────

def build_skills_keyboard(chat_id: str, onboarding: bool = False) -> InlineKeyboardMarkup:
    user = get_user(chat_id)
    area = user.get("area", "dev")
    selected = user.get("skills", [])
    skills = AREA_SKILLS.get(area, {})

    buttons = []
    row = []
    for key, name in skills.items():
        check = "✅" if key in selected else "⬜"
        row.append(InlineKeyboardButton(f"{check} {name}", callback_data=f"skill:{key}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    buttons.append([
        InlineKeyboardButton("✅ Todas", callback_data="skill:all"),
        InlineKeyboardButton("❌ Ninguna", callback_data="skill:none"),
    ])
    if onboarding:
        buttons.append([InlineKeyboardButton("➡️ Siguiente", callback_data="onboard_skills_done")])
    else:
        buttons.append([InlineKeyboardButton("💾 Guardar", callback_data="action:save_skills")])
    return InlineKeyboardMarkup(buttons)


def build_platform_keyboard(chat_id: str, onboarding: bool = False) -> InlineKeyboardMarkup:
    user = get_user(chat_id)
    selected = user.get("platforms", [])
    buttons = []
    for key, info in PLATFORMS.items():
        check = "✅" if key in selected else "⬜"
        buttons.append([InlineKeyboardButton(
            f"{check} {info['emoji']} {info['name']}", callback_data=f"platform:{key}"
        )])
    buttons.append([
        InlineKeyboardButton("✅ Todas", callback_data="platform:all"),
        InlineKeyboardButton("❌ Ninguna", callback_data="platform:none"),
    ])
    if onboarding:
        buttons.append([InlineKeyboardButton("➡️ Siguiente", callback_data="onboard_platforms_done")])
    else:
        buttons.append([InlineKeyboardButton("🔍 Buscar", callback_data="action:search")])
    return InlineKeyboardMarkup(buttons)


# ── Commands ──────────────────────────────────────────────────

async def cmd_paginas(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if await require_onboarding(update):
        return
    chat_id = str(update.effective_chat.id)
    await update.message.reply_text(
        "¿Dónde buscamos? 👇",
        reply_markup=build_platform_keyboard(chat_id),
    )


async def cmd_skills(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if await require_onboarding(update):
        return
    chat_id = str(update.effective_chat.id)
    await update.message.reply_text(
        "¿Qué habilidades? 👇",
        reply_markup=build_skills_keyboard(chat_id),
    )


async def cmd_filtros(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if await require_onboarding(update):
        return
    buttons = [[InlineKeyboardButton(l, callback_data=f"exp:{k}")] for k, l in EXPERIENCE_LEVELS.items()]
    await update.message.reply_text("📊 Tu nivel:", reply_markup=InlineKeyboardMarkup(buttons))


async def cmd_cv(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if await require_onboarding(update):
        return
    await update.message.reply_text("📄 Envíame tu CV como archivo o pégalo como texto.")
    ctx.user_data["waiting_cv"] = True


async def cmd_miperfil(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if await require_onboarding(update):
        return
    chat_id = str(update.effective_chat.id)
    user = get_user(chat_id)
    area = JOB_AREAS.get(user.get("area", ""), {}).get("name", "—")
    area_key = user.get("area", "")
    skills_map = AREA_SKILLS.get(area_key, {})
    skills = [skills_map.get(s, s) for s in user.get("skills", [])]
    platforms = [PLATFORMS[p]["name"] for p in user.get("platforms", []) if p in PLATFORMS]
    exp = EXPERIENCE_LEVELS.get(user.get("experience", "any"), "—")
    cv = "✅" if user.get("cv_file_id") or user.get("cv_text") else "❌"

    await update.message.reply_text(
        f"🎯 Área: {area}\n"
        f"🛠️ Skills: {', '.join(skills) or '—'}\n"
        f"🌐 Páginas: {', '.join(platforms) or '—'}\n"
        f"📊 Nivel: {exp}\n"
        f"📄 CV: {cv}",
    )


async def cmd_alertas(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if await require_onboarding(update):
        return
    buttons = [
        [
            InlineKeyboardButton("1h", callback_data="alert:60"),
            InlineKeyboardButton("3h", callback_data="alert:180"),
            InlineKeyboardButton("6h", callback_data="alert:360"),
            InlineKeyboardButton("12h", callback_data="alert:720"),
        ],
        [InlineKeyboardButton("🔕 Desactivar", callback_data="alert:off")],
    ]
    await update.message.reply_text(
        "¿Cada cuánto busco ofertas nuevas?",
        reply_markup=InlineKeyboardMarkup(buttons),
    )


# ── /buscar ───────────────────────────────────────────────────

async def cmd_buscar(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if await require_onboarding(update):
        return
    chat_id = str(update.effective_chat.id)
    user = get_user(chat_id)
    if not user.get("platforms"):
        await update.message.reply_text("Primero elige dónde buscar -> /paginas")
        return
    await run_search(chat_id, update.message.reply_text)


async def run_search(chat_id: str, send, hours: int = 168):
    user = get_user(chat_id)
    platforms = user.get("platforms", [])
    keywords = get_user_keywords(chat_id)
    exp_filter = user.get("experience", "any")
    area = user.get("area", "dev")
    area_name = JOB_AREAS.get(area, {}).get("name", "General")

    time_label = f"{hours}h" if hours <= 48 else f"{hours // 24}d"
    await send(f"🔍 Buscando en {area_name} (últimas {time_label})...")

    # Set keywords, time range, and area for scrapers
    set_keywords(keywords)
    set_max_hours(hours)
    set_area(area)

    # Build a search query for scrapers that support it
    search_query = get_search_query(chat_id)

    all_jobs = []
    for pk in platforms:
        if pk in SCRAPER_MAP:
            try:
                if pk in QUERY_SCRAPERS:
                    all_jobs.extend(SCRAPER_MAP[pk](search_query))
                else:
                    all_jobs.extend(SCRAPER_MAP[pk]())
            except Exception as e:
                logger.error(f"Error {pk}: {e}")

    # Filter by experience
    if exp_filter == "junior":
        all_jobs = [j for j in all_jobs if not any(w in j["title"].lower() for w in ["senior", "lead", "staff", "principal"])]
    elif exp_filter == "mid":
        all_jobs = [j for j in all_jobs if not any(w in j["title"].lower() for w in ["junior", "jr", "intern", "staff", "principal"])]

    # Spam filter
    user_bl = user.get("blacklist", [])
    clean_jobs = []
    spam_count = 0
    for job in all_jobs:
        result = is_spam(job, user_bl)
        if result["is_spam"]:
            spam_count += 1
            continue
        job["_warning"] = result.get("reason", "") if result.get("warning") else ""
        clean_jobs.append(job)
    all_jobs = clean_jobs

    # Check for new jobs
    seen = load_seen()
    new_jobs = []
    for job in all_jobs:
        jid = hashlib.md5(f"{job['title']}|{job['company']}|{job['source']}".encode()).hexdigest()
        if jid not in seen:
            new_jobs.append(job)
            seen.add(jid)
    save_seen(seen)

    if not all_jobs:
        # Offer to expand time range
        if hours < 720:  # Less than 30 days
            next_options = {168: 336, 336: 720}  # 7d->14d->30d
            next_hours = next_options.get(hours, hours * 2)
            next_label = f"{next_hours // 24} días"
            buttons = [
                [InlineKeyboardButton(f"🔄 Buscar últimos {next_label}", callback_data=f"search_hours:{next_hours}")],
                [InlineKeyboardButton("🔄 Último mes", callback_data="search_hours:720")],
            ]
            await send(
                f"😔 No hay ofertas de {area_name} en las últimas {time_label}.\n"
                "¿Ampliamos el rango?",
                reply_markup=InlineKeyboardMarkup(buttons),
            )
        else:
            await send("😔 Nada ni en el último mes. Prueba /skills o /paginas para ampliar.")
        return

    jobs_to_show = new_jobs if new_jobs else all_jobs[:15]
    spam_msg = f" · 🚫 {spam_count} spam" if spam_count else ""
    await send(f"📊 {len(all_jobs)} encontradas · {len(new_jobs)} nuevas{spam_msg}")

    for i, job in enumerate(jobs_to_show[:15], 1):
        salary = f"\n💰 {job['salary']}" if job.get("salary") and job["salary"].strip() else ""
        loc = f" · 📍 {job['location']}" if job.get("location") else ""
        apply = f"\n{job['apply_type']}" if job.get("apply_type") else ""
        posted = f" · 🕐 {job['posted']}" if job.get("posted") else ""
        warning = f"\n⚠️ {job['_warning']}" if job.get("_warning") else ""
        msg = f"<b>{job['title']}</b>\n🏢 {job['company']} · {job['source']}{loc}{posted}{salary}{apply}{warning}"

        company_safe = job.get("company", "")[:30].replace(":", "_")
        buttons = []
        if job.get("url"):
            buttons.append([InlineKeyboardButton("Ver oferta ->", url=job["url"])])
        buttons.append([InlineKeyboardButton("🚫 Spam", callback_data=f"spam:{company_safe}")])
        kb = InlineKeyboardMarkup(buttons)
        await send(msg, parse_mode="HTML", reply_markup=kb)

    if len(all_jobs) > 15:
        await send(f"... y {len(all_jobs) - 15} más.")


# ── Callbacks ─────────────────────────────────────────────────

async def handle_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = str(query.message.chat_id)
    data = query.data
    send = query.message.reply_text

    # ── Area selection (onboarding step 1) ──
    if data.startswith("area:"):
        area = data.split(":")[1]
        if area == "other":
            ctx.user_data["waiting_custom_area"] = True
            await query.edit_message_text("✏️ Escríbeme las palabras clave de lo que buscas (ej: 'diseño web, branding'):")
            return
        update_user(chat_id, {"area": area, "skills": []})
        area_name = JOB_AREAS[area]["name"]
        await query.edit_message_text(f"🎯 {area_name} ✅")
        # Step 2: skills
        kb = build_skills_keyboard(chat_id, onboarding=True)
        await send("¿Qué habilidades manejas? 👇", reply_markup=kb)

    # ── Skill toggles ──
    elif data.startswith("skill:"):
        key = data.split(":")[1]
        user = get_user(chat_id)
        area = user.get("area", "dev")
        if key == "all":
            update_user(chat_id, {"skills": list(AREA_SKILLS.get(area, {}).keys())})
        elif key == "none":
            update_user(chat_id, {"skills": []})
        else:
            toggle_skill(chat_id, key)
        onboarding = not get_user(chat_id).get("onboarded")
        kb = build_skills_keyboard(chat_id, onboarding=onboarding)
        await query.edit_message_reply_markup(reply_markup=kb)

    # ── Onboarding: skills done -> platforms ──
    elif data == "onboard_skills_done":
        await query.edit_message_text("🛠️ Skills guardados ✅")
        kb = build_platform_keyboard(chat_id, onboarding=True)
        await send("¿Dónde buscamos? 👇", reply_markup=kb)

    # ── Platform toggles ──
    elif data.startswith("platform:"):
        key = data.split(":")[1]
        if key == "all":
            update_user(chat_id, {"platforms": list(PLATFORMS.keys())})
        elif key == "none":
            update_user(chat_id, {"platforms": []})
        else:
            toggle_platform(chat_id, key)
        onboarding = not get_user(chat_id).get("onboarded")
        kb = build_platform_keyboard(chat_id, onboarding=onboarding)
        await query.edit_message_reply_markup(reply_markup=kb)

    # ── Onboarding: platforms done -> ready! ──
    elif data == "onboard_platforms_done":
        update_user(chat_id, {"onboarded": True})
        await query.edit_message_text("🌐 Páginas guardadas ✅")
        await send(
            "🎉 ¡Listo! Ya puedes buscar.\n\n"
            "📄 /cv si quieres subir tu hoja de vida.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔍 Buscar ofertas", callback_data="action:search")],
            ]),
        )

    # ── Experience ──
    elif data.startswith("exp:"):
        level = data.split(":")[1]
        update_user(chat_id, {"experience": level})
        await query.edit_message_text(f"📊 {EXPERIENCE_LEVELS.get(level, level)} ✅")
        buttons = [[InlineKeyboardButton(l, callback_data=f"salary:{k}")] for k, l in SALARY_RANGES.items()]
        await send("💰 ¿Rango salarial?", reply_markup=InlineKeyboardMarkup(buttons))

    # ── Salary ──
    elif data.startswith("salary:"):
        rk = data.split(":")[1]
        update_user(chat_id, {"salary_range": rk})
        await query.edit_message_text(f"💰 {SALARY_RANGES.get(rk, rk)} ✅")

    # ── Alerts ──
    elif data.startswith("alert:"):
        value = data.split(":")[1]
        if value == "off":
            update_user(chat_id, {"auto_notify": False})
            for job in ctx.job_queue.get_jobs_by_name(f"auto_{chat_id}"):
                job.schedule_removal()
            await query.edit_message_text("🔕 Alertas desactivadas.")
        else:
            minutes = int(value)
            update_user(chat_id, {"auto_notify": True, "notify_interval": minutes})
            for job in ctx.job_queue.get_jobs_by_name(f"auto_{chat_id}"):
                job.schedule_removal()
            ctx.job_queue.run_repeating(
                auto_search_cb, interval=minutes * 60,
                first=minutes * 60, name=f"auto_{chat_id}", data=chat_id,
            )
            h = minutes // 60
            await query.edit_message_text(f"🔔 Alertas cada {h}h activadas.")

    # ── Spam report ──
    elif data.startswith("spam:"):
        company = data.split(":", 1)[1].replace("_", ":")
        buttons = [
            [InlineKeyboardButton("🚫 Solo para mí", callback_data=f"block_me:{company}")],
            [InlineKeyboardButton("🚫 Reportar para todos", callback_data=f"block_all:{company}")],
            [InlineKeyboardButton("❌ Cancelar", callback_data="spam_cancel")],
        ]
        await query.edit_message_reply_markup(
            reply_markup=InlineKeyboardMarkup(buttons),
        )

    elif data.startswith("block_me:"):
        company = data.split(":", 1)[1]
        add_to_user_blacklist(chat_id, company)
        await query.edit_message_text(f"🚫 <b>{company}</b> bloqueada para ti. No la verás más.", parse_mode="HTML")

    elif data.startswith("block_all:"):
        company = data.split(":", 1)[1].lower().strip()
        add_to_user_blacklist(chat_id, company)
        # Add to global blacklist
        gl = load_global_blacklist()
        if company not in gl:
            gl.append(company)
            save_global_blacklist(gl)
        await query.edit_message_text(f"🚫 <b>{company}</b> reportada y bloqueada para todos.", parse_mode="HTML")

    elif data == "spam_cancel":
        await query.edit_message_reply_markup(reply_markup=None)

    # ── Search with time range ──
    elif data.startswith("search_hours:"):
        hours = int(data.split(":")[1])
        await run_search(chat_id, send, hours=hours)

    # ── Search ──
    elif data == "action:search":
        await run_search(chat_id, send)

    # ── Save skills (non-onboarding) ──
    elif data == "action:save_skills":
        user = get_user(chat_id)
        area = user.get("area", "dev")
        skills_map = AREA_SKILLS.get(area, {})
        names = [skills_map.get(s, s) for s in user.get("skills", [])]
        await query.edit_message_text(f"💾 {', '.join(names)} ✅")


# ── Auto search ──────────────────────────────────────────────

async def auto_search_cb(ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = ctx.job.data
    user = get_user(chat_id)
    keywords = get_user_keywords(chat_id)
    set_keywords(keywords)
    set_max_hours(24)
    set_area(user.get("area", "dev"))
    search_query = get_search_query(chat_id)

    all_jobs = []
    for pk in user.get("platforms", []):
        if pk in SCRAPER_MAP:
            try:
                if pk in QUERY_SCRAPERS:
                    all_jobs.extend(SCRAPER_MAP[pk](search_query))
                else:
                    all_jobs.extend(SCRAPER_MAP[pk]())
            except Exception:
                pass

    seen = load_seen()
    new_jobs = []
    for job in all_jobs:
        jid = hashlib.md5(f"{job['title']}|{job['company']}|{job['source']}".encode()).hexdigest()
        if jid not in seen:
            new_jobs.append(job)
            seen.add(jid)
    save_seen(seen)

    if new_jobs:
        await ctx.bot.send_message(chat_id, f"🔔 {len(new_jobs)} oferta(s) nueva(s)!")
        for job in new_jobs[:10]:
            salary = f" · 💰 {job['salary']}" if job.get("salary") else ""
            msg = f"<b>{job['title']}</b>\n🏢 {job['company']} · {job['source']}{salary}"
            kb = None
            if job.get("url"):
                kb = InlineKeyboardMarkup([[InlineKeyboardButton("Ver ->", url=job["url"])]])
            await ctx.bot.send_message(chat_id, msg, parse_mode="HTML", reply_markup=kb)


# ── Documents (CV) ───────────────────────────────────────────

async def handle_document(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    doc = update.message.document
    if doc.file_size > 10 * 1024 * 1024:
        await update.message.reply_text("Muy grande. Max 10MB.")
        return

    file = await ctx.bot.get_file(doc.file_id)
    buf = BytesIO()
    await file.download_to_memory(buf)
    buf.seek(0)
    update_user(chat_id, {"cv_file_id": doc.file_id})

    content = buf.read()
    try:
        text = content.decode("utf-8", errors="ignore")
        if len(text.strip()) > 50:
            update_user(chat_id, {"cv_text": text[:5000]})
    except Exception:
        pass

    await update.message.reply_text("📄 CV guardado ✅")


# ── Text messages ────────────────────────────────────────────

async def handle_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    text = update.message.text
    user = get_user(chat_id)

    # Custom area keywords during onboarding
    if ctx.user_data.get("waiting_custom_area"):
        ctx.user_data["waiting_custom_area"] = False
        keywords = [k.strip().lower() for k in text.split(",") if k.strip()]
        update_user(chat_id, {"area": "other", "custom_keywords": keywords, "skills": []})
        await update.message.reply_text(f"🎯 Buscaré: {', '.join(keywords)} ✅")
        # Skip skills (custom area has no predefined skills), go to platforms
        kb = build_platform_keyboard(chat_id, onboarding=True)
        await update.message.reply_text("¿Dónde buscamos? 👇", reply_markup=kb)
        return

    # Not onboarded
    if not user.get("onboarded") and not ctx.user_data.get("waiting_cv"):
        await update.message.reply_text("Primero configúrate -> /start")
        return

    # CV as text
    if ctx.user_data.get("waiting_cv"):
        if len(text) > 50:
            update_user(chat_id, {"cv_text": text[:5000]})
            ctx.user_data["waiting_cv"] = False
            await update.message.reply_text("📄 CV guardado ✅")
            return
        else:
            await update.message.reply_text("Muy corto. Pega tu CV completo o envíalo como archivo.")
            return

    # AI chat
    await update.message.chat.send_action("typing")
    response = await ai_response(text, user)
    try:
        await update.message.reply_text(response, parse_mode="HTML")
    except Exception:
        await update.message.reply_text(response)


# ── Main ─────────────────────────────────────────────────────

def main():
    print("Job Hunter Bot starting...")

    if not TOKEN:
        print("[ERROR] TELEGRAM_BOT_TOKEN no configurado")
        return

    app = ApplicationBuilder().token(TOKEN).post_init(post_init).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("reset", cmd_reset))
    app.add_handler(CommandHandler("buscar", cmd_buscar))
    app.add_handler(CommandHandler("paginas", cmd_paginas))
    app.add_handler(CommandHandler("skills", cmd_skills))
    app.add_handler(CommandHandler("filtros", cmd_filtros))
    app.add_handler(CommandHandler("cv", cmd_cv))
    app.add_handler(CommandHandler("miperfil", cmd_miperfil))
    app.add_handler(CommandHandler("alertas", cmd_alertas))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    print("[OK] Bot listo!")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
