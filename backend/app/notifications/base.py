from abc import ABC, abstractmethod


class AbstractChannelProvider(ABC):
    @abstractmethod
    def send(self, approval: dict | None, message: str, base_url: str = "http://localhost:3000") -> bool:
        pass


_providers: dict[str, AbstractChannelProvider] = {}


def register_provider(name: str, provider: AbstractChannelProvider):
    _providers[name] = provider


def send_notification(channel: str, approval: dict | None, message: str, base_url: str = "http://localhost:3000") -> bool:
    provider = _providers.get(channel)
    if provider is None:
        raise NotImplementedError(f"No provider registered for channel '{channel}'")
    return provider.send(approval, message, base_url)
