from bitrixapp.models import BitrixModel


def label_from_instance(instance: BitrixModel) -> str:
    if hasattr(instance, 'full_name'):
        name = instance.full_name
    elif hasattr(instance, 'name'):
        name = instance.name
    elif hasattr(instance, 'title'):
        name = instance.title
    else:
        name = ''

    if hasattr(instance, 'bx_id'):
        bx_id = instance.bx_id
    else:
        bx_id = ''

    if name and bx_id:
        return f'#{bx_id} {name}'
    elif name:
        return f'{name}'
    else:
        return str(instance)
