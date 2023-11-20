from django.urls import reverse_lazy

import bitrixapp.views


class BitrixInstallView(bitrixapp.views.bitrix24.BitrixInstallView):
    success_url = reverse_lazy('index')


class BitrixEntrypointView(bitrixapp.views.bitrix24.BitrixEntrypointView):
    success_url = reverse_lazy('index')
