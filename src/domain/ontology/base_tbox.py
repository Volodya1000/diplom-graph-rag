"""Базовый T-Box — ядро онтологии."""

from src.domain.ontology.schema import SchemaClass, SchemaStatus

BASE_TBOX_CLASSES: list[SchemaClass] = [
    # ---- Верхний уровень ----
    SchemaClass(
        name="Человек",
        status=SchemaStatus.CORE,
        description="Люди: персоналии, должностные лица, авторы, персонажи",
    ),
    SchemaClass(
        name="ФизическоеЛицо",
        status=SchemaStatus.CORE,
        parent="Человек",
        description="Физическое лицо",
    ),
    SchemaClass(
        name="ЮридическоеЛицо",
        status=SchemaStatus.CORE,
        description="Юридическое лицо: организация, компания, ведомство, учреждение",
    ),
    SchemaClass(
        name="Организация",
        status=SchemaStatus.CORE,
        parent="ЮридическоеЛицо",
        description="Организации: компании, учреждения, ведомства",
    ),
    SchemaClass(
        name="Место",
        status=SchemaStatus.CORE,
        description="Места: города, страны, здания, географические объекты",
    ),
    SchemaClass(
        name="Дата",
        status=SchemaStatus.CORE,
        description="Даты: конкретные даты, периоды, сроки",
    ),
    SchemaClass(
        name="Событие",
        status=SchemaStatus.CORE,
        description="События: мероприятия, инциденты, встречи, действия",
    ),
    SchemaClass(
        name="Процесс",
        status=SchemaStatus.CORE,
        description="Бизнес-процессы, процедуры, workflow",
    ),
    SchemaClass(
        name="Продукт",
        status=SchemaStatus.CORE,
        description="Продукты: изделия, объекты, еда, предметы, документы",
    ),
    SchemaClass(
        name="Понятие",
        status=SchemaStatus.CORE,
        description="Понятия: термины, методы, технологии, абстракции",
    ),
    SchemaClass(
        name="Система",
        status=SchemaStatus.CORE,
        description="Система: организационная, информационная или IT-система",
    ),
    # ---- Подклассы ----
    SchemaClass(
        name="ГосударственныйОрган",
        status=SchemaStatus.CORE,
        description="Государственные организации и ведомства",
        parent="Организация",
    ),
    SchemaClass(
        name="Компания",
        status=SchemaStatus.CORE,
        description="Коммерческие компании и предприятия",
        parent="Организация",
    ),
    SchemaClass(
        name="НормативныйПравовойАкт",
        status=SchemaStatus.CORE,
        parent="Документ",
        description="Нормативно-правовой акт: закон, указ, декрет",
    ),
    SchemaClass(
        name="ЛокальныйНормативныйАкт",
        status=SchemaStatus.CORE,
        parent="Документ",
        description="Локальный нормативный акт, положение, инструкция",
    ),
    SchemaClass(
        name="Технология",
        status=SchemaStatus.CORE,
        parent="Понятие",
        description="Технологии, фреймворки, языки программирования",
    ),
    SchemaClass(
        name="ПериодВремени",
        status=SchemaStatus.CORE,
        parent="Дата",
        description="Временные интервалы: периоды, сроки, эпохи, диапазоны дат",
    ),
    SchemaClass(
        name="Адрес",
        status=SchemaStatus.CORE,
        parent="Место",
        description="Конкретный адрес, координаты, помещение, офис",
    ),
    SchemaClass(
        name="Роль",
        status=SchemaStatus.CORE,
        description="Должность, роль, профессия (CEO, разработчик, директор и т.д.)",
    ),
    SchemaClass(
        name="Проект",
        status=SchemaStatus.CORE,
        description="Проекты, инициативы, программы, задачи",
    ),
    SchemaClass(
        name="Документ",
        status=SchemaStatus.CORE,
        description="Документы, контракты, публикации, отчёты",
    ),
    SchemaClass(
        name="Стартап",
        status=SchemaStatus.CORE,
        parent="Компания",
        description="Стартапы и молодые компании",
    ),
    SchemaClass(
        name="ДочерняяКомпания",
        status=SchemaStatus.CORE,
        parent="Компания",
        description="Дочерние компании и филиалы",
    ),
]
