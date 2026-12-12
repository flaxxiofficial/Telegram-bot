import os
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "8958881453:AAF3Z-67ugxPQ8A0vWyfBMz10uidUCbJKpc")
DEFAULT_DB_URL = "https://ansar-engine-default-rtdb.asia-southeast1.firebasedatabase.app"
PORT = int(os.getenv("PORT", "10000"))


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format: str, *args) -> None:
        return


def start_health_server() -> None:
    server = HTTPServer(("0.0.0.0", PORT), HealthHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()


def normalize_url(db_url: str, path: str) -> str:
    base = db_url.rstrip("/")
    clean_path = path.strip("/")
    if clean_path:
        return f"{base}/{clean_path}.json"
    return f"{base}/.json"


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Bot live hai.\n"
        "Commands:\n"
        "/get [path]\n"
        "/patch <path> <json_object>\n"
        "/put <path> <json_value>\n"
        "/delete <path>"
    )


async def patch_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /patch <path> <json_object>")
        return

    path = context.args[0]
    raw_json = " ".join(context.args[1:])

    try:
        payload = json.loads(raw_json)
        if not isinstance(payload, dict):
            await update.message.reply_text("PATCH requires a JSON object, e.g. {\"key\": \"val\"}")
            return
    except json.JSONDecodeError as exc:
        await update.message.reply_text(f"Invalid JSON: {exc}")
        return

    url = normalize_url(DEFAULT_DB_URL, path)
    resp = requests.patch(url, json=payload, timeout=15)
    await update.message.reply_text(f"HTTP {resp.status_code}\n{resp.text[:1500]}")


async def put_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /put <path> <json_value>")
        return

    path = context.args[0]
    raw_json = " ".join(context.args[1:])

    try:
        payload = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        await update.message.reply_text(f"Invalid JSON: {exc}")
        return

    url = normalize_url(DEFAULT_DB_URL, path)
    resp = requests.put(url, json=payload, timeout=15)
    await update.message.reply_text(f"HTTP {resp.status_code}\n{resp.text[:1500]}")


async def delete_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if len(context.args) != 1:
        await update.message.reply_text("Usage: /delete <path>")
        return

    path = context.args[0]
    url = normalize_url(DEFAULT_DB_URL, path)
    resp = requests.delete(url, timeout=15)
    await update.message.reply_text(f"HTTP {resp.status_code}\n{resp.text[:1500]}")


async def get_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    path = context.args[0] if context.args else ""
    url = normalize_url(DEFAULT_DB_URL, path)
    resp = requests.get(url, timeout=15)
    await update.message.reply_text(f"HTTP {resp.status_code}\n{resp.text[:1500]}")


def main() -> None:
    start_health_server()
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("get", get_cmd))
    app.add_handler(CommandHandler("patch", patch_cmd))
    app.add_handler(CommandHandler("put", put_cmd))
    app.add_handler(CommandHandler("delete", delete_cmd))
    app.run_polling()


if __name__ == "__main__":
    main()

