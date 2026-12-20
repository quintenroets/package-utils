from __future__ import annotations

import operator
import os
import typing
from functools import cached_property
from typing import TYPE_CHECKING, Any, Generic, TypeVar

from .lazy_secrets import create_lazy_secrets
from .models import Config as Config_
from .models import Models
from .models import Options as Options_
from .models import Secrets as Secrets_

if TYPE_CHECKING:  # pragma: nocover
    from collections.abc import Callable

T = TypeVar("T")


class Context(Generic[Options_, Config_, Secrets_]):
    def __init__(
        self,
        Options: type[Options_] | None = None,  # noqa: N803
        Config: type[Config_] | None = None,  # noqa: N803
        Secrets: type[Secrets_] | None = None,  # noqa: N803
    ) -> None:
        self.models = Models[Options_, Config_, Secrets_](Options, Config, Secrets)

    @cached_property
    def options(self) -> Options_:
        return create(self.models.Options, operator.call)

    @cached_property
    def config(self) -> Config_:
        return create(self.models.Config, load_config, self.options)

    @cached_property
    def secrets(self) -> Secrets_:
        return create(self.models.Secrets, create_lazy_secrets)

    @cached_property
    def is_running_in_ci(self) -> bool:
        return (
            "GITHUB_ACTIONS" in os.environ and "PYTEST_CURRENT_TEST" not in os.environ
        )


def create(model: type[T] | None, creator: Callable[..., Any], *args: object) -> T:
    return typing.cast("T", None if model is None else creator(model, *args))


def load_config(model: type[T], options: object) -> T:
    path = getattr(options, "config_path", None)
    if path is None:
        from superpathlib import Path  # noqa: PLC0415

        package = model.__module__.split(".")[0]
        path = Path.script_assets / package / "config" / "config.yaml"
    content = path.cached_yaml
    return load_from_dict(model, content) if content else model()


def load_from_dict(model: type[T], content: dict[str, Any]) -> T:
    import dacite  # noqa: PLC0415

    from package_utils.dataclasses.mixins import default_config  # noqa: PLC0415

    return dacite.from_dict(model, content, config=default_config)
