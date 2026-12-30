from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any, get_args, get_origin, get_type_hints

from fast_depends import Depends as FastDepends
from fast_depends import inject
from fastapi import params


def _convert_annotation(annotation: Any) -> Any:
    if get_origin(annotation) is not Annotated:
        return annotation

    args = get_args(annotation)
    base, *metadata = args

    converted_metadata = []

    for item in metadata:
        if isinstance(item, params.Depends):
            converted_metadata.append(
                FastDepends(
                    dependency=item.dependency,  # type: ignore[arg-type]
                    use_cache=item.use_cache,
                )
            )
        else:
            converted_metadata.append(item)

    return Annotated[
        base,
        *converted_metadata,
    ]


def _dependencies(annotation: Any) -> list[Callable[..., Any]]:
    if get_origin(annotation) is not Annotated:
        return []

    dependencies = []

    for metadata in get_args(annotation)[1:]:
        if isinstance(metadata, params.Depends) and metadata.dependency is not None:
            dependencies.append(metadata.dependency)

    return dependencies


def _convert_dependency_tree(
    func: Callable[..., Any],
    originals: dict[int, tuple[Callable[..., Any], dict[str, Any]]],
    visited: set[int] | None = None,
) -> None:
    if visited is None:
        visited = set()

    func_id = id(func)

    if func_id in visited:
        return

    visited.add(func_id)

    hints = get_type_hints(
        func,
        include_extras=True,
    )

    for name, annotation in hints.items():
        for dependency in _dependencies(annotation):
            _convert_dependency_tree(dependency, originals, visited)

        hints[name] = _convert_annotation(annotation)

    originals.setdefault(func_id, (func, dict(func.__annotations__)))
    func.__annotations__ = hints


def inject_fastapi(
    func: Callable[..., Any],
) -> Callable[..., Any]:
    originals: dict[int, tuple[Callable[..., Any], dict[str, Any]]] = {}
    _convert_dependency_tree(func, originals)
    try:
        return inject(func, cast=False, cast_result=False)
    finally:
        for original_func, annotations in originals.values():
            original_func.__annotations__ = annotations
