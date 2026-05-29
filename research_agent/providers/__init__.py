def create_embedding_client(settings: dict):
    from .embedding import create_embedding_client as factory

    return factory(settings)


def create_llm_client(settings: dict):
    from .llm import create_llm_client as factory

    return factory(settings)


__all__ = ["create_embedding_client", "create_llm_client"]
