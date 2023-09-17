.. BitrixApp documentation master file, created by
   sphinx-quickstart on Wed Sep 15 22:38:25 2021.
   You can adapt this file completely to your liking, but it should at least
   contain the root `toctree` directive.

Welcome to BitrixApp's documentation!
=====================================

Приложение содержит базовый функционал для построения расширений для Битрикс24
-----------------------------------------------------------------------------

Модели (:ref:`bitrixapp.models module`)
   абстрактные и реальные, используются для сохранения данных, получаемых при
   использовании синхронизаторов

Синхронизаторы (:ref:`bitrixapp.sync package`)
   для удобного получения информации из Битрикс24

Вьюхи (:ref:`bitrixapp.views module`)
   для создания страниц входа и установки приложения, работы с провайдерами и
   обработки вебхуков

Задачи (:ref:`bitrixapp.tasks module`)
   для установки приложения с запуском начальной синхронизации, для явной
   синхронизации и для обработки вебхуков

Конфиги (:ref:`bitrixapp.config module`)
   на основе которых настраивается приложение. Пример конфигурации можно найти
   в настройках тестового проекта

:ref:`Сигналы для запуска бизнес-процессов`


Подробное описание
------------------

.. toctree::
   :maxdepth: 1

   bitrixapp



Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
