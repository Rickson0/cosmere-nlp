# schema_docs.py
SCHEMA_DOCS: dict[str, dict] = {
    # --- Identidade ---
    "id": dict(
        grupo="Identidade", tipo="Int64",
        descricao="Identificador único da linha (par pergunta+resposta).",
        exemplo="12345", origem=None,
        notas="Chave primária. Único estável para joins.",
    ),

    # --- Temporal ---
    "event_date": dict(
        grupo="Temporal", tipo="String",
        descricao="Data do evento (quando a declaração foi feita).",
        exemplo="2019-03-14", origem=None,
        notas="String ISO — parsear com str.to_date() antes de usar.",
    ),
    "date": dict(
        grupo="Temporal", tipo="String",
        descricao="Data associada à pergunta/resposta.",
        exemplo="2019-03-15", origem=None,
        notas="Se event_date == date na maioria das linhas, consolidar.",
    ),
    "year": dict(
        grupo="Temporal", tipo="String",
        descricao="Ano do evento como texto.",
        exemplo="2019", origem="event_date",
        notas="Redundante com year_int. NÃO usar em filtros/gráficos.",
    ),
    "year_int": dict(
        grupo="Temporal", tipo="Int32",
        descricao="Ano do evento como inteiro.",
        exemplo="2019", origem="year",
        notas="Canônico para filtros e eixo temporal.",
    ),

    # --- Texto ---
    "question": dict(
        grupo="Texto", tipo="String",
        descricao="Pergunta feita ao autor.",
        exemplo="Will Kaladin...",
        origem=None, notas="Pode estar paráfrase — checar paraphrased.",
    ),
    "answer": dict(
        grupo="Texto", tipo="String",
        descricao="Resposta textual do autor.",
        exemplo="RAFO.", origem=None, notas=None,
    ),
    "full_text": dict(
        grupo="Texto", tipo="String",
        descricao="Concatenação question + answer.",
        exemplo="...", origem="question + answer",
        notas="Evita recomputar; não é fonte de verdade.",
    ),
    "answer_len": dict(
        grupo="Texto", tipo="Int64",
        descricao="Comprimento do answer em caracteres.",
        exemplo="42", origem="len(answer)",
        notas="Validar contra len(answer) — já houve divergência.",
    ),
    "paraphrased": dict(
        grupo="Texto", tipo="Boolean",
        descricao="Pergunta foi parafraseada (não literal).",
        exemplo="False", origem=None,
        notas="Filtrar antes de análises de linguagem.",
    ),

    # --- Classificação primária ---
    "primary_intent": dict(
        grupo="Classificação", tipo="String",
        descricao="Intent principal (único) da pergunta.",
        exemplo="cosmere_lore", origem="intents",
        notas="Use este para agregações. intents é multi-label.",
    ),
    "intents": dict(
        grupo="Classificação", tipo="List(String)",
        descricao="Todos os intents detectados (multi-label).",
        exemplo="['cosmere_lore','publishing']", origem=None,
        notas="Explode antes de contar; primary_intent é derivado dele.",
    ),
    "conv_types": dict(
        grupo="Classificação", tipo="List(String)",
        descricao="Tipos de convenção/evento em que ocorreu.",
        exemplo="['JordanCon']", origem=None, notas=None,
    ),
    "arcanum_tags": dict(
        grupo="Classificação", tipo="List(String)",
        descricao="Tags do Arcanum (taxonomia oficial).",
        exemplo="['mistborn','era2']", origem=None,
        notas="Cardinalidade alta — usar Top-N + Outros.",
    ),

    # --- Flags de resposta ---
    "is_rafo": dict(
        grupo="Flags resposta", tipo="Boolean",
        descricao="Resposta é um RAFO (Read And Find Out).",
        exemplo="False", origem=None,
        notas="Correlaciona com is_evasive.",
    ),
    "is_confirmed": dict(
        grupo="Flags resposta", tipo="Boolean",
        descricao="Declaração confirmada pelo autor.",
        exemplo="True", origem=None, notas=None,
    ),
    "is_denied": dict(
        grupo="Flags resposta", tipo="Boolean",
        descricao="Declaração negada pelo autor.",
        exemplo="False", origem=None,
        notas="Mutuamente exclusivo com is_confirmed? Validar.",
    ),
    "is_evasive": dict(
        grupo="Flags resposta", tipo="Boolean",
        descricao="Resposta evasiva (não confirma nem nega).",
        exemplo="False", origem=None, notas=None,
    ),
    "is_annotation": dict(
        grupo="Flags resposta", tipo="Boolean",
        descricao="É uma anotação editorial, não resposta.",
        exemplo="False", origem=None,
        notas="Excluir de análises de Q&A.",
    ),
    "is_joke": dict(
        grupo="Flags resposta", tipo="Boolean",
        descricao="Resposta em tom de piada.",
        exemplo="False", origem=None, notas=None,
    ),

    # --- Flags de tópico ---
    "is_cosmere_lore": dict(
        grupo="Flags tópico", tipo="Boolean",
        descricao="Pergunta sobre lore do Cosmere.",
        exemplo="True", origem=None, notas=None,
    ),
    "is_writing_craft": dict(
        grupo="Flags tópico", tipo="Boolean",
        descricao="Pergunta sobre ofício de escrita.",
        exemplo="False", origem=None, notas=None,
    ),
    "is_publishing": dict(
        grupo="Flags tópico", tipo="Boolean",
        descricao="Pergunta sobre publicação/mercado.",
        exemplo="False", origem=None, notas=None,
    ),
    "is_personal": dict(
        grupo="Flags tópico", tipo="Boolean",
        descricao="Pergunta sobre vida pessoal do autor.",
        exemplo="False", origem=None, notas=None,
    ),

    # --- NER bruto ---
    "entities": dict(
        grupo="NER bruto", tipo="List(Struct{category, name})",
        descricao="Todas as entidades extraídas, com categoria.",
        exemplo="[{'category':'character','name':'Kaladin'}]",
        origem=None,
        notas="Fonte de verdade do NER. ent_* são derivados daqui.",
    ),
    "entity_count": dict(
        grupo="NER bruto", tipo="Int64",
        descricao="Número total de entidades na linha.",
        exemplo="3", origem="len(entities)",
        notas="Deve ser igual a sum(n_*). Validar.",
    ),
    "entity_categories": dict(
        grupo="NER bruto", tipo="List(String)",
        descricao="Categorias distintas presentes na linha.",
        exemplo="['character','location']",
        origem="entities.category.unique()",
        notas=None,
    ),

    # --- NER por tipo (8 colunas) ---
    "ent_shards": dict(
        grupo="NER por tipo", tipo="List(String)",
        descricao="Nomes de Shards mencionados.", exemplo="['Honor']",
        origem="entities[category=='shard'].name", notas="Taxonomia fechada (~16).",
    ),
    "ent_planets": dict(
        grupo="NER por tipo", tipo="List(String)",
        descricao="Planetas mencionados.", exemplo="['Roshar']",
        origem="entities[category=='planet'].name", notas=None,
    ),
    "ent_magic_system": dict(
        grupo="NER por tipo", tipo="List(String)",
        descricao="Sistemas de magia mencionados.", exemplo="['Surgebinding']",
        origem="entities[category=='magic_system'].name", notas=None,
    ),
    "ent_metals": dict(
        grupo="NER por tipo", tipo="List(String)",
        descricao="Metais mencionados.", exemplo="['atium']",
        origem="entities[category=='metal'].name", notas="Taxonomia fechada (~16).",
    ),
    "ent_concepts": dict(
        grupo="NER por tipo", tipo="List(String)",
        descricao="Conceitos mencionados.", exemplo="['Realmatic Theory']",
        origem="entities[category=='concept'].name", notas=None,
    ),
    "ent_character": dict(
        grupo="NER por tipo", tipo="List(String)",
        descricao="Personagens mencionados.", exemplo="['Kaladin']",
        origem="entities[category=='character'].name",
        notas="Cardinalidade alta — Top-N + Outros.",
    ),
    "ent_locations": dict(
        grupo="NER por tipo", tipo="List(String)",
        descricao="Locais mencionados.", exemplo="['Urithiru']",
        origem="entities[category=='location'].name", notas=None,
    ),
    "ent_books": dict(
        grupo="NER por tipo", tipo="List(String)",
        descricao="Livros mencionados.", exemplo="['The Way of Kings']",
        origem="entities[category=='book'].name", notas=None,
    ),

    # --- Contadores por tipo (16 colunas) ---
    "n_shards": dict(
        grupo="NER contadores", tipo="UInt32",
        descricao="Quantos Shards na linha.", exemplo="1",
        origem="len(ent_shards)", notas=None,
    ),
    "has_shards": dict(
        grupo="NER contadores", tipo="Boolean",
        descricao="Menciona ao menos um Shard.", exemplo="True",
        origem="n_shards > 0", notas=None,
    ),
}