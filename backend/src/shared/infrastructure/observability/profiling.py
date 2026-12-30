import pyroscope  # type: ignore[import-untyped]

from shared.infrastructure.config import Environment, ObservabilityConfig


def configure_profiling(config: ObservabilityConfig, environment: Environment) -> bool:
    """Start the Pyroscope sampler. Returns True when enabled.

    Call once per process after fork: the sampler thread isn't inherited.
    """
    if not config.pyroscope_server_address:
        return False

    pyroscope.configure(
        application_name=config.service_name,
        server_address=config.pyroscope_server_address,
        tags={"env": environment.value},
    )
    return True


__all__ = ["configure_profiling"]
