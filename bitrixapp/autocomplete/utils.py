from bitrixapp.models import BitrixModel


def label_from_instance(instance: BitrixModel) -> str:
    if hasattr(instance, 'full_name'):
        return f'#{instance.bx_id} {instance.full_name}'
    elif hasattr(instance, 'title'):
        return f'#{instance.bx_id} {instance.title}'
    elif hasattr(instance, 'name'):
        return f'#{instance.bx_id} {instance.name}'
    return str(instance)
