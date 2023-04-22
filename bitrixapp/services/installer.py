from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api


def set_entity_card(integrartion: Integration, entity: str, *, params: dict,
                    default_card: list, field_name: str,
                    after_field: str) -> None:
    entity = entity.replace('_', '.')
    assert entity in ['crm.company', 'crm.contact', 'crm.deal', 'crm.lead']

    api = get_api(integrartion)

    response = api.call(f'{entity}.details.configuration.get', params=params)

    card = response['result']

    # похоже, что пустой ответ на запрос юзерской карточки означает, что у
    # юзера включена общая карточка (которая уже обновлена отдельно),
    # и если обновление будет продолжено, то вместо общей у юзера появится
    # своя карточка, что может привести к неразберихе
    if not card and params['scope'] == 'P':
        return

    card = card or default_card

    skip_field_names = ['', field_name]
    new_card = []
    for section in card:
        section_new = {}
        for section_key, section_value in section.items():
            if section_key == 'elements':
                elements = []
                for element in section_value:
                    if element['name'] not in skip_field_names:
                        elements.append(element)
                        if element['name'] == after_field:
                            elements.append({
                                'name': field_name,
                                'optionFlags': '1',
                            })
                section_new[section_key] = elements
            else:
                section_new[section_key] = section_value
        new_card.append(section_new)

    params['data'] = new_card
    response = api.call(f'{entity}.details.configuration.set', params=params)
