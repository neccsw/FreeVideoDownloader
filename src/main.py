import logging

from freevideodownloader.bot import build_application

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)


def main() -> None:
    app = build_application()
    print("Bot is up and running! Press Ctrl+C to stop.")
    app.run_polling()


if __name__ == "__main__":
    main()
