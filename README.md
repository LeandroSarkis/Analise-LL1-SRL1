# Ply-Lexer — Analisador léxico e sintático (LL(1) e SLR(1))

Analisador de um subconjunto de uma linguagem tipo C:

- declaração de variáveis (`int`, `float`, `double`), inclusive vetores/matrizes com inicializador;
- atribuição, `if` / `else` / `else if`, `while`, `for`, `return`, chamadas de função;
- expressões aritméticas, relacionais, lógicas (`&&`, `||`) e ternário (`? :`);
- `#include <...>`, `#define` (com ou sem parâmetros), `typedef struct` e funções (`int main()`).

O **scanner** usa PLY (`ply.lex`). Os **analisadores sintáticos** (FIRST/FOLLOW, tabela LL(1),
coleção de itens LR(0), tabela SLR(1)) são implementados do zero, sem `ply.yacc` nem outro
gerador de parser.

## Requisitos e instalação

- Python 3 (desenvolvido com 3.12) e a biblioteca `ply`.
- Terminal com suporte a UTF-8 (as tabelas usam caracteres de moldura). Recomendado: Windows Terminal,
  PowerShell moderno ou qualquer terminal Linux/macOS.

Dentro da pasta do projeto:

```bash
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Windows (cmd)
.venv\Scripts\activate.bat
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

> Execute **todos** os comandos abaixo a partir da pasta do projeto (onde está o `main.py`).

## Como executar

```bash
python main.py                     # analisa o código de exemplo embutido em lexico.py (LL(1) e SLR(1))
python main.py teste.c             # analisa um arquivo (teste.c é um programa pequeno de exemplo)
python main.py programa.c -a ll1   # só o LL(1)   (opções: ll1, slr1, ambos — padrão: ambos)
```

### Opções de exibição

| Opção | O que mostra |
|---|---|
| `--tokens` | tabela com linha, classe do léxico, terminal da gramática e lexema, mais a cadeia de tokens |
| `--first-follow` | tabela com os conjuntos FIRST e FOLLOW de cada não-terminal |
| `--tabela` | tabela de análise: LL(1) (lookahead → produção) ou SLR(1) (ACTION/GOTO, com legenda das reduções `rN`) |
| `--itens` | coleção canônica de itens LR(0), com as transições de cada estado (só SLR(1)) |
| `--nucleo` | junto com `--itens`: mostra só o núcleo de cada estado, sem os itens adicionados pelo fecho (a saída cai de ~1600 para ~900 linhas) |
| `--passos` | execução passo a passo: pilha, próximos tokens e ação |
| `--arvore` | árvore de derivação |
| `--exportar PASTA` | grava 4 CSVs (separador `;`, abrem direto no Excel): `tabela_ll1.csv` e `tabela_slr1.csv` (tabelas de análise) e `passos_ll1.csv` e `passos_slr1.csv` (tabela de casamento: passo, pilha, entrada e ação, **completos**, sem truncar). Os passos são do programa analisado, então indique o arquivo: `python main.py teste.c --exportar saida` |

### Opções para a apresentação

| Opção | Efeito |
|---|---|
| `--nt A,B,...` | limita `--first-follow` e a tabela LL(1) a esses não-terminais (separados por vírgula, sem espaço). Ex.: `--nt expressao,comando,fator` |
| `--estados 0-3,10` | limita `--itens` e a tabela SLR(1) a esses estados (números e intervalos) |
| `--sem-cor` | desliga as cores (use ao redirecionar a saída para um arquivo ou se o terminal mostrar símbolos como `←[32m`) |
| `--cor` | força as cores mesmo fora de um terminal |

As cores ficam ligadas automaticamente quando a saída é um terminal (e desligadas em arquivos/pipes ou
se a variável `NO_COLOR` existir). Convenção: **não-terminal** em ciano, **TERMINAL** em verde,
**ε** em amarelo, **$** em magenta. Sem cor, a distinção continua: terminais em MAIÚSCULAS, não-terminais em minúsculas.

Exemplos:

```bash
python main.py --first-follow --nt expressao,comando,fator   # FIRST/FOLLOW de poucos símbolos (cabe na tela)
python main.py -a ll1 --tabela --nt expressao                # só as linhas de "expressao" da tabela LL(1)
python main.py -a slr1 --itens --estados 0-3                 # só os estados I0 a I3
python main.py -a slr1 --itens --nucleo                      # todos os estados, só o núcleo
python main.py -a slr1 --itens --sem-cor > itens.txt         # tudo num arquivo, para consultar depois
python main.py teste.c -a ll1 --passos --arvore              # execução + árvore de um programa pequeno
python main.py teste.c --exportar saida                      # cria as tabelas e os passos em saida/*.csv
```

### Código de saída

| Código | Significado |
|---|---|
| `0` | entrada aceita |
| `1` | erro léxico ou sintático na entrada |
| `2` | a gramática tem conflitos (não é LL(1)/SLR(1)) — ou argumento inválido na linha de comando |

## Estrutura do projeto

| Arquivo | Função |
|---|---|
| `main.py` | ponto de entrada: lê o código, roda scanner e analisadores e escolhe o que exibir |
| `visual.py` | apresentação no terminal: cores, tabelas com bordas e quebra de linha (só formatação) |
| `lexico.py` | scanner (PLY, apenas `ply.lex`) e o código de exemplo embutido |
| `fluxo_tokens.py` | converte os tokens do léxico nos terminais da gramática (separa operadores/delimitadores, reconhece `main`, `struct`, `typedef`) e acrescenta `$` |
| `gramatica.py` | leitura da gramática e cálculo de FIRST/FOLLOW |
| `analisador_ll1.py` | tabela LL(1), análise preditiva com pilha e exportação em CSV |
| `analisador_slr1.py` | itens LR(0), tabela ACTION/GOTO, análise SLR(1) e exportação em CSV |
| `comum.py` | utilitários compartilhados: símbolos `ε` e `$`, token, erro sintático e árvore de derivação |
| `gramaticas/ll1.txt` | gramática transformada para LL(1) |
| `gramaticas/slr1.txt` | gramática para SLR(1) (recursão à esquerda mantida) |
| `TRANSFORMACAO_GRAMATICA.md` | explica as transformações aplicadas à gramática |
| `test_analisadores.py` | testes automatizados |
| `teste.c` | programa pequeno para demonstrar `--passos` e `--arvore` |
| `exemplos/erro_lexico.c` | programa com caractere inválido (`%`) — gera erro léxico |
| `exemplos/erro_sintatico.c` | programa com expressão incompleta (`1 + ;`) — gera erro sintático |
| `sintatico.py` | versão do 1º bimestre com `ply.yacc`; **não faz parte** deste trabalho |
| `parsetab.py`, `parser.out` | gerados automaticamente por `sintatico.py` (ignorados no git) |

## Testes

```bash
python -m unittest -v
```

Cobrem programas válidos e inválidos, ausência de conflitos nas duas gramáticas, detecção de conflitos,
linha do erro e precedência/associatividade de operadores.

## Roteiro sugerido para a apresentação

1. **Léxico:** `python main.py teste.c --tokens` — tabela de tokens e a cadeia que entra no parser.
2. **FIRST/FOLLOW:** `python main.py --first-follow --nt expressao,comando,fator` — um recorte que cabe na tela;
   mostrar a legenda (ε = vazio, $ = fim da entrada). Para a tabela completa, rode sem `--nt`.
3. **LL(1):** `python main.py teste.c -a ll1 --tabela --nt expressao,lista_comandos` e depois
   `python main.py teste.c -a ll1 --passos` — pilha com o topo à esquerda, expansões e `casar`.
4. **SLR(1):** `python main.py -a slr1 --itens --estados 0-3`, `python main.py -a slr1 --tabela --estados 0-3` e
   `python main.py teste.c -a slr1 --passos` — pilha com o topo à direita, `empilhar` e `reduzir`.
5. **Erros:** `python main.py exemplos/erro_lexico.c` e `python main.py exemplos/erro_sintatico.c` —
   o primeiro erro é reportado com linha e (no sintático) os tokens esperados.
6. **Árvore:** `python main.py teste.c -a ll1 --arvore`.

## Limitações conhecidas

A análise **para no primeiro erro**. O que **não** é aceito:

- **Erro léxico** (caractere inválido): `!` sozinho (só existe `!=`), `%`, `&` e `|` sozinhos (só `&&` e `||`),
  `.` (acesso a campo) e aspas simples (`'a'`).
- **Erro sintático**, porque o scanner lê como identificador ou como dois símbolos:
  - `char` e `void` viram `IDENTIFICADOR` (logo, `void f()` e `char c;` falham); só `int`, `float` e `double` são tipos;
  - `++`, `--` e `+=` não existem: `i++` é lido como dois `+`. No `for`, o incremento deve ser uma atribuição (`i = i + 1`);
  - `return;` sem valor, e variáveis globais fora de funções;
  - `#include "arquivo.h"` com aspas (só `<arquivo.h>`).
- Corpo de `if`, `while`, `for` e `else` precisa de chaves `{ }`.
- A checagem de `main` é só um aviso depois da análise (espera exatamente uma função `main`).

Para suportar algo novo, inclua o token em `lexico.py`, o mapeamento em `fluxo_tokens.py` e a regra nas duas gramáticas
(`gramaticas/ll1.txt` e `gramaticas/slr1.txt`).
