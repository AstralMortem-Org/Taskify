from functools import cache
from typing import Annotated

from celery import Celery
from fastapi import Depends

from shared.application.exceptions import ServiceUnavailable
from shared.application.ports.cache import ICacheClient
from shared.application.ports.email import IEmailSender
from shared.application.ports.events import IEventPublisher
from shared.application.ports.storage import IStorage
from shared.infrastructure.cache import RedisCache
from shared.infrastructure.config import Config
from shared.infrastructure.container import Container, get_container
from shared.infrastructure.email import ConsoleEmailSender, QueuedEmailSender
from shared.infrastructure.events import RedisEventPublisher
from shared.infrastructure.storage import S3Storage

# ============= CORE ==========================================
ContainerDep = Annotated[Container, Depends(get_container)]


async def get_config(container: ContainerDep):
    return container.config


ConfigDep = Annotated[Config, Depends(get_config)]

# ============ CACHE =========================================


async def get_cache(container: ContainerDep):
    return RedisCache(container.redis_client, container.config.cache.redis_key_prefix)


CacheDep = Annotated[ICacheClient, Depends(get_cache)]

# ============ EVENTS ========================================


async def get_event_publisher(container: ContainerDep):
    return RedisEventPublisher(
        container.redis_client, container.config.cache.redis_key_prefix
    )


EventPublisherDep = Annotated[IEventPublisher, Depends(get_event_publisher)]

# ============ EMAIL =========================================


@cache
def _celery_producer(broker_url: str, key_prefix: str) -> Celery:
    producer = Celery("producer", broker=broker_url)
    producer.conf.broker_transport_options = {"global_keyprefix": key_prefix}
    return producer


async def get_email_sender(config: ConfigDep):
    if not config.email.smtp_host:
        return ConsoleEmailSender()
    return QueuedEmailSender(
        _celery_producer(str(config.celery.broker_url), config.cache.redis_key_prefix)
    )


EmailSenderDep = Annotated[IEmailSender, Depends(get_email_sender)]

# ============ STORAGE =======================================


async def get_storage(container: ContainerDep):
    if container.s3_client is None:
        raise ServiceUnavailable(msg="Object storage is not configured")
    return S3Storage(container.s3_client, container.config.storage)


async def get_optional_storage(container: ContainerDep):
    if container.s3_client is None:
        return None
    return S3Storage(container.s3_client, container.config.storage)


OptionalStorageDep = Annotated[IStorage | None, Depends(get_optional_storage)]
StorageDep = Annotated[IStorage, Depends(get_storage)]
