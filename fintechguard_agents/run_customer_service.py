import argparse
import asyncio
from pathlib import Path

from agents import Runner, SQLiteSession

from fintechguard_agents.customer_service_agent import customer_service_agent


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "agent_sessions.sqlite3"


async def run_conversation(
    session_id: str,
    db_path: Path,
    first_message: str | None,
) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    session = SQLiteSession(
        session_id=session_id,
        db_path=db_path,
    )

    try:
        print(f"Conversa persistida — ID: {session_id}")
        print(f"Banco local: {db_path}")
        print("Digite /sair para encerrar.\n")

        message = first_message
        while True:
            if message is None:
                try:
                    message = await asyncio.to_thread(input, "Você: ")
                except EOFError:
                    break

            if message.strip().lower() in {"/sair", "/exit", "sair"}:
                break

            if not message.strip():
                message = None
                continue

            result = await Runner.run(
                customer_service_agent,
                input=message,
                session=session,
            )
            print(f"FintechGuard: {result.final_output}\n")

            # --message executa somente um turno para permitir reiniciar
            # o processo e demonstrar a retomada com o mesmo ID.
            if first_message is not None:
                break
            message = None
    finally:
        session.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Conversa com o agente e persiste o histórico via SQLiteSession."
        )
    )
    parser.add_argument(
        "--session-id",
        default="tp5-demo",
        help="ID estável para retomar esta conversa após reiniciar o script.",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Arquivo SQLite local (ignorado pelo Git).",
    )
    parser.add_argument(
        "--message",
        help="Processa um único turno e encerra, útil para demonstrar retomada.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.session_id.strip():
        raise ValueError("O ID da sessão não pode ser vazio.")

    asyncio.run(
        run_conversation(
            session_id=args.session_id,
            db_path=args.db_path,
            first_message=args.message,
        )
    )


if __name__ == "__main__":
    main()
