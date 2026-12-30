from boards.application import history
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.entities import Card


async def stop_all(uow: IBoardUnitOfWork, card: Card) -> None:
    """Of everybody who works on the card: it is done. They still log the time."""
    for timer in await uow.timers.list_running(card.id):
        timer.stop()
        await uow.timers.save(timer)
        uow.announce(history.user_topic(timer.user_id))
