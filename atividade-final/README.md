# Atividade Final — Motor de Descontos e Limite de Gastos

Disciplina: Laboratório de Engenharia de Software
Professor: Prof. Juan Hassam

## Estrutura

```
atividade-final/
├── src/
│   ├── ledger.py       # Entry, AccountLedger (AD1)
│   ├── strategy.py     # NoDiscountStrategy, TieredCashbackStrategy (AD2)
│   └── repository.py   # AccountRepository, PostgresAccountRepository, InMemoryAccountRepository (AD3)
├── tests/
│   └── test_ledger.py  # pytest (AD4)
├── requirements.txt
└── pytest.ini
```

## AD1 — Modelo e Validação

- `Entry` e `AccountLedger` bloqueiam valores zerados ou negativos levantando `ValueError`.
- Limite mensal padrão: **R$ 2000,00** (`DEFAULT_MONTHLY_LIMIT` em `src/ledger.py`).
- **O que acontece se uma nova despesa ultrapassar o limite mensal?** A transação é **rejeitada antes de ser persistida**: `AccountLedger.register_expense` soma o valor da nova despesa ao total já gasto no mês e, se ultrapassar o limite, levanta `MonthlyLimitExceededError` sem chamar o repositório — ou seja, nenhum registro é salvo (ver `test_expense_exceeding_monthly_limit_is_rejected_and_not_persisted`).

## AD2 — Padrão Strategy

- `NoDiscountStrategy`: não aplica nenhum benefício (cashback = 0).
- `TieredCashbackStrategy`: aplica cashback progressivo por faixas de valor:
  - valor < R$ 100,00 → 0%
  - R$ 100,00 ≤ valor < R$ 500,00 → 2%
  - valor ≥ R$ 500,00 → 5%
- A estratégia é aplicada no momento do registro (`AccountLedger.register_expense`), podendo ser trocada em tempo de execução via `set_strategy`.
- **Qual regra define o percentual quando o valor fica exatamente na faixa de transição?** O limite inferior de cada faixa é **inclusivo**: um valor exatamente igual ao piso de uma faixa (ex.: R$ 100,00 ou R$ 500,00) já pertence à faixa superior, não à inferior. Isso é testado em `test_tiered_cashback_boundary_values`.

## AD3 — Repository e Persistência

- `AccountRepository` (classe abstrata em `src/repository.py`) define o contrato de persistência (`save_entry`, `list_entries_by_month`), mantendo `AccountLedger` sem conhecimento de como os dados são armazenados.
- `PostgresAccountRepository` (`src/repository.py`) é a implementação concreta para um SGBD relacional (PostgreSQL via SQLAlchemy), configurada pela variável de ambiente `DATABASE_URL` — não usa SQLite.
- `InMemoryAccountRepository` (`src/repository.py`) é usada nos testes automatizados para não depender de um banco real.
- **Caminho/nome da classe do repositório:** `src/repository.py` → `AccountRepository` (interface) e `PostgresAccountRepository` (implementação concreta para PostgreSQL).

## AD4 — Testes (pytest)

`tests/test_ledger.py` cobre:

- Validação de valores zerados/negativos.
- Limite mensal (dentro do limite, excedendo o limite, exatamente no limite restante).
- Estorno/falha: despesa que ultrapassa o limite não é persistida no repositório.
- Troca de `Strategy` em tempo de execução, inclusive no meio do mês (afetando só lançamentos futuros).
- **5 cenários de borda** não óbvios no enunciado:
  1. Valor exatamente igual ao limite restante do mês é aceito (não só "menor que").
  2. O limite mensal é isolado por mês/ano (gasto em março não afeta abril).
  3. Cashback exatamente no piso de cada faixa (R$ 99,99 vs R$ 100,00; R$ 499,99 vs R$ 500,00).
  4. Troca de estratégia no meio do mês não altera retroativamente lançamentos já registrados.
  5. Despesa inválida com valor negativo também é bloqueada (não só zero).

## AD5 — Entrega

- Link da pasta da entrega: https://github.com/Leti-10/Entregas-lab.EngSoftware/tree/main/atividade-final
- Comando para rodar os testes:

  ```
  cd atividade-final
  pip install -r requirements.txt
  pytest
  ```

- **Maior bug ou dúvida resolvida na implementação:** o maior cuidado foi decidir o critério de faixa na `TieredCashbackStrategy` (limite inclusivo no piso) e garantir que ele fosse realmente testado nos valores de fronteira (R$ 99,99/R$ 100,00 e R$ 499,99/R$ 500,00), já que um erro de "off-by-one" nessa comparação faria o cashback mudar de faixa silenciosamente sem que nenhum teste "óbvio" (valores no meio da faixa) detectasse o problema.
