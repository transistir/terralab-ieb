# Dicionário do registro de atividade

Significado de cada campo do registro (G-REGISTRO) e dos anexos. Pedido do bloco J, Q15. Código: `models_registros.py::AtividadeRegistro`, verificado em 2026-11-16. "Sem decisão" quer dizer que o significado institucional ainda não foi confirmado.

## Campos do registro

| Campo | Significado | Obrigatório para finalizar | Decisões / observação |
|---|---|---|---|
| `projeto`, `componente`, `atividade` | Hierarquia do registro, escolhida em cascata no formulário | sim | DEC-22: a apuração deve ler a hierarquia a partir da atividade |
| `subatividade`, `subatividade_outro` | Detalhamento da atividade, ou texto livre em "Outros" | não | Pertence à atividade do registro (DEC-22) |
| `equipe_projeto` | Pessoa da equipe que registra (autor, no projeto) | derivado do usuário | DEC-32 |
| `equipe_adicional` | Outras pessoas da equipe presentes | não | — |
| `data_inicio` | Data do fato: início da atividade | sim | DEC-19 |
| `data_final` | Encerramento da atividade; referência do alerta de rascunho pendente | sim | DEC-43 |
| `local` | Onde a atividade ocorreu (texto; hoje um só) | sim | DEC-15: vários locais; não conta como alcance |
| `descricao` | Descrição do que foi feito | sim | Insumo do relatório (DEC-28) |
| `desafios` | Dificuldades encontradas (até 255 caracteres) | não | Sem decisão; relação com o resultado na rodada do qualitativo (PC-07) |
| `propostas` | Encaminhamentos propostos (até 255) | não | Sem decisão; idem |
| `sucesso` | Destaque ou caso de sucesso (até 255) | não | Sem decisão; idem |
| `melhores_praticas` | Boas práticas observadas (até 255) | não | Sem decisão; idem |
| `comentarios` | Observações livres | não | Sem decisão |
| `sem_controle_lista` | Marca atividade em que não houve controle nominal de presença | não | Rótulo `D08` em comentário do código (legado; não é a decisão [D8](../decisoes/D8-banco.md)) |
| `email_organizacao` | E-mail digitado para receber a notificação | sim (`views/atividade_form.py::_validar_campos_obrigatorios_finalizacao`) | Hoje recebe o PDF completo, com fotos e listas. Planejado (DEC-41, transistir/terralab-ieb#63): só aviso com link |
| `usuario` | Conta que criou o registro | automático | — |
| `status` | Rascunho ou finalizado (validado: planejado) | — | DEC-39 |
| `finalizado_em` | Momento da finalização | automático | Data de criação: planejada (B4, DEC-19) |
| `deleted_at` | Exclusão lógica (soft-delete) | — | DEC-10 |

## Anexos e resultados

| Elemento | Significado | Decisões / observação |
|---|---|---|
| `AtividadeRegistroFoto` (`fotos/`) | Fotos da atividade | DEC-41: só quem tem papel no projeto; consentimento de imagem |
| `AtividadeRegistroListaPresenca` (`listas_presenca/`) | Listas de presença: meio de verificação das participações | DEC-41; [D1a](../decisoes/D1a-pessoas.md); dados pessoais |
| Satélites (G-SATELITE) | Resultado por indicador | Ver as fichas em `mapa/` |
