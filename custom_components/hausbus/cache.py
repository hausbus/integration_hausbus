"""Merkt sich die bekannten Module, damit beim Start sofort alle Entities da sind."""

from __future__ import annotations

import importlib
from typing import Any

from pyhausbus.de.hausbus.homeassistant.proxy import ProxyFactory
from pyhausbus.de.hausbus.homeassistant.proxy.controller.data.ModuleId import ModuleId
from pyhausbus.de.hausbus.homeassistant.proxy.controller.params.EFirmwareId import EFirmwareId
from pyhausbus.ObjectId import ObjectId

STORAGE_KEY = "hausbus.modules"
STORAGE_VERSION = 1


class CachedConfiguration:
    """Die beiden Werte der Modul-Konfiguration, die die Integration braucht."""

    def __init__(self, fcke: int, startup_delay: int) -> None:
        self._fcke = fcke
        self._startup_delay = startup_delay

    def getFCKE(self) -> int:
        return self._fcke

    def getStartupDelay(self) -> int:
        return self._startup_delay


def to_cache(model_type: str, module: ModuleId, configuration: Any, channels: list) -> dict[str, Any]:
    """Beschreibt ein Modul als JSON-faehiges Dictionary."""
    return {
        "model_type": model_type,
        "module_id": [
            module.getName(),
            module.getSize(),
            module.getMajorRelease(),
            module.getMinorRelease(),
            module.getFirmwareId().value,
        ],
        "fcke": configuration.getFCKE(),
        "startup_delay": configuration.getStartupDelay(),
        "channels": [[channel.getObjectId(), channel.getName()] for channel in channels],
    }


def from_cache(data: dict[str, Any]) -> tuple[str, ModuleId, CachedConfiguration, list]:
    """Baut aus einem gespeicherten Eintrag wieder die Objekte der Lib."""
    name, size, major, minor, firmware = data["module_id"]
    module = ModuleId(name, size, major, minor, EFirmwareId(firmware))
    configuration = CachedConfiguration(data["fcke"], data["startup_delay"])

    channels = []
    for object_id, channel_name in data["channels"]:
        path = ProxyFactory.getBusClassNameForClass(ObjectId(object_id).getClassId())
        cls = getattr(importlib.import_module(path), path.rsplit(".", 1)[-1])
        channel = cls(object_id)
        channel.setName(channel_name)
        channels.append(channel)

    return data["model_type"], module, configuration, channels


def signature(data: dict[str, Any]) -> tuple:
    """Alles, was bei einer Aenderung neue Entities noetig macht."""
    return (
        data["model_type"],
        data["module_id"][4],
        data["fcke"],
        data["startup_delay"],
        tuple(sorted((object_id, name) for object_id, name in data["channels"])),
    )
