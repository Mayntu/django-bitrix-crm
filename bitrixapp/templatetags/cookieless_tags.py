from django import template

register = template.Library()


@register.inclusion_tag('bitrixapp/cookieless.html', takes_context=True)
def cookieless(context):
    return context
