from django.shortcuts import render
from django.urls import reverse_lazy

import bitrixapp.views

from django.views import View


class BitrixInstallView(bitrixapp.views.bitrix24.BitrixInstallView):
    success_url = reverse_lazy('index')


class BitrixEntrypointView(bitrixapp.views.bitrix24.BitrixEntrypointView):
    success_url = reverse_lazy('index')



class DealsListView(View):
    def get(self, request, *args, **kwargs):
        return render(self.request, "example_app/deals_list.html", {"test" : 123})
