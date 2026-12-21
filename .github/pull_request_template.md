## O que muda

<!-- Resumo curto e a issue, sempre por extenso: transistir/terralab-ieb#N -->

## Como testar

<!-- Comandos e passos para o teste local -->

## Checklist

- [ ] Issue citada por extenso (`transistir/terralab-ieb#N`), inclusive em "Closes".
- [ ] PR aberto contra `develop`, nunca contra `main`.
- [ ] Testes Django: `docker exec -w /app/src terralab-ieb-django-1 python manage.py test ieb.tests --noinput`.
- [ ] Nenhum arquivo de código passou de 400 linhas.

### Conhecimento do projeto

- [ ] Tocou apuração, formulário de registro, models de indicadores ou metas, satélites, dashboards ou relatórios? Então:
  - [ ] criou ou atualizou a decisão em `docs/conhecimento/decisoes/`, ou declarou abaixo que nenhuma decisão muda;
  - [ ] atualizou a ficha ou o mapa em `docs/conhecimento/mapa/` e o glossário afetado.
- [ ] Rodou o verificador: `python3 ferramentas/verificar_conhecimento.py --indice`.
- [ ] Mudança no `AGENTS.md` está em PR próprio.
- [ ] Nenhum dado pessoal, credencial ou identificador de registro real no PR.

<!-- Decisões afetadas (IDs) ou "nenhuma decisão muda": -->
