"""Apresentação da saída no terminal: cores, tabelas com quebra de linha e destaques.

Este módulo só cuida de FORMATAÇÃO. Nenhum algoritmo (FIRST/FOLLOW, LL(1), SLR(1))
depende dele; ele apenas recebe os resultados já calculados e os desenha.

Convenção de cores (também funciona sem cor: MAIÚSCULAS = terminal, minúsculas = não-terminal):
    não-terminal  ciano      TERMINAL  verde      ε  amarelo      $  magenta
"""
import os
import re
import shutil
import sys

from comum import EPSILON, FIM

# --------------------------------------------------------------------------- cores
_CODIGOS = {
    'negrito': '1', 'tenue': '2',
    'vermelho': '31', 'verde': '32', 'amarelo': '33',
    'azul': '34', 'magenta': '35', 'ciano': '36',
}
_cor_ativa = False


def configurar_cor(modo='auto'):
    """modo: 'auto' (só em terminal, respeita NO_COLOR), 'sempre' ou 'nunca'."""
    global _cor_ativa
    if modo == 'nunca':
        _cor_ativa = False
    elif modo == 'sempre':
        _cor_ativa = True
    else:
        _cor_ativa = sys.stdout.isatty() and 'NO_COLOR' not in os.environ
    if _cor_ativa and os.name == 'nt':
        os.system('')   # habilita sequências ANSI no console do Windows 10+


def estilo(texto, *nomes):
    if not _cor_ativa or not nomes:
        return texto
    codigos = ';'.join(_CODIGOS[n] for n in nomes)
    return f"\033[{codigos}m{texto}\033[0m"


_RE_NAO_TERMINAL = re.compile(r"^[a-z_][a-z0-9_']*$")
_RE_TERMINAL = re.compile(r"^[A-Z][A-Z0-9_]*$")


def estilo_simbolo(s):
    """Estilos de um símbolo gramatical conforme sua natureza."""
    if s == EPSILON:
        return ('negrito', 'amarelo')
    if s == FIM:
        return ('negrito', 'magenta')
    if _RE_TERMINAL.match(s):
        return ('verde',)
    if _RE_NAO_TERMINAL.match(s):
        return ('ciano',)
    return ('tenue',)          # números de estado, setas, reticências...


def largura_terminal():
    return shutil.get_terminal_size(fallback=(120, 30)).columns


# --------------------------------------------------------------------------- células
# item       = (texto, estilos)
# parágrafo  = (prefixo | None, [itens], separador)      (prefixo também é um item)
# célula     = lista de parágrafos (cada parágrafo é quebrado separadamente)

def _item_simbolo(s):
    return (s, estilo_simbolo(s))


def celula_texto(texto, estilos=()):
    if not texto:
        return []
    return [(None, [(p, estilos) for p in texto.split(' ')], ' ')]


def celula_simbolos(simbolos):
    """Sequência de símbolos separados por espaço, cada um com sua cor."""
    return [(None, [_item_simbolo(s) for s in simbolos], ' ')] if simbolos else []


def _ordem(s):
    return (2 if s == FIM else 1 if s == EPSILON else 0, s)


def celula_conjunto(simbolos):
    """Conjunto ordenado (ε e $ por último), separado por vírgulas."""
    itens = [_item_simbolo(s) for s in sorted(simbolos, key=_ordem)]
    return [(None, itens, ', ')]


def celula_producao(corpo, prefixo=None):
    itens = [_item_simbolo(s) for s in corpo] if corpo else [_item_simbolo(EPSILON)]
    return [(prefixo, itens, ' ')]


# --------------------------------------------------------------------------- quebra de linha
def _largura_item(item):
    return len(item[0])


def _largura_natural(par):
    prefixo, itens, sep = par
    corpo = sum(_largura_item(i) for i in itens) + len(sep) * max(len(itens) - 1, 0)
    return (_largura_item(prefixo) if prefixo else 0) + corpo


def _largura_minima(par):
    prefixo, itens, _ = par
    maior = max((_largura_item(i) for i in itens), default=0)
    return (_largura_item(prefixo) if prefixo else 0) + maior


def _quebrar(par, largura):
    """Quebra um parágrafo em linhas -> lista de (texto_puro, texto_colorido)."""
    prefixo, itens, sep = par
    recuo = _largura_item(prefixo) if prefixo else 0
    util = max(largura - recuo, 1)
    fim_linha = sep.rstrip()
    linhas, atual, tam = [], [], 0
    for item in itens:
        tl = _largura_item(item)
        extra = tl + (len(sep) if atual else 0)
        if atual and tam + extra + len(fim_linha) > util:
            linhas.append(atual)
            atual, tam, extra = [], 0, tl
        atual.append(item)
        tam += extra
    if atual or not linhas:
        linhas.append(atual)

    resultado = []
    for k, linha in enumerate(linhas):
        if prefixo and k == 0:
            ini_p, ini_c = prefixo[0], estilo(prefixo[0], *prefixo[1])
        else:
            ini_p = ini_c = ' ' * recuo
        corpo_p = sep.join(t for t, _ in linha)
        corpo_c = sep.join(estilo(t, *e) for t, e in linha)
        if k < len(linhas) - 1 and fim_linha:
            corpo_p += fim_linha
            corpo_c += fim_linha
        resultado.append((ini_p + corpo_p, ini_c + corpo_c))
    return resultado


def _linhas_celula(celula, largura):
    linhas = []
    for par in celula:
        linhas.extend(_quebrar(par, largura))
    return linhas or [('', '')]


# --------------------------------------------------------------------------- tabela
def tabela(cabecalhos, grupos, largura_max=None):
    """Desenha uma tabela com bordas e retorna a lista de linhas de texto.

    grupos: lista de grupos; cada grupo é uma lista de linhas; cada linha é uma lista de
    células (uma por coluna). Uma linha separadora é desenhada ENTRE grupos."""
    n = len(cabecalhos)
    largura_max = (largura_max or largura_terminal()) - 1
    naturais = [len(h) for h in cabecalhos]
    minimas = [len(h) for h in cabecalhos]
    for grupo in grupos:
        for linha in grupo:
            for c, celula in enumerate(linha):
                for par in celula:
                    naturais[c] = max(naturais[c], _largura_natural(par))
                    minimas[c] = max(minimas[c], _largura_minima(par))
    larguras = list(naturais)
    while sum(larguras) + 3 * n + 1 > largura_max:
        reduziveis = [c for c in range(n) if larguras[c] > minimas[c]]
        if not reduziveis:
            break
        c = max(reduziveis, key=lambda k: larguras[k])
        larguras[c] -= 1

    def borda(esq, meio, dir_):
        return esq + meio.join('─' * (w + 2) for w in larguras) + dir_

    def linha_de(celulas_quebradas):
        altura = max(len(c) for c in celulas_quebradas)
        saida = []
        for k in range(altura):
            partes = []
            for c, linhas in enumerate(celulas_quebradas):
                puro, colorido = linhas[k] if k < len(linhas) else ('', '')
                partes.append(' ' + colorido + ' ' * (larguras[c] - len(puro)) + ' ')
            saida.append('│' + '│'.join(partes) + '│')
        return saida

    saida = [borda('┌', '┬', '┐')]
    cab = []
    for c, h in enumerate(cabecalhos):
        cab.append([(h, estilo(h, 'negrito', 'amarelo'))])
    saida += linha_de(cab)
    saida.append(borda('├', '┼', '┤'))
    for g, grupo in enumerate(grupos):
        if g:
            saida.append(borda('├', '┼', '┤'))
        for linha in grupo:
            saida += linha_de([_linhas_celula(celula, larguras[c]) for c, celula in enumerate(linha)])
    saida.append(borda('└', '┴', '┘'))
    return saida


def imprimir_tabela(cabecalhos, grupos):
    print('\n'.join(tabela(cabecalhos, grupos)))


# --------------------------------------------------------------------------- blocos de texto
def titulo(texto):
    larg = max(40, min(largura_terminal() - 1, 100))
    barra = '═' * larg
    print(f"\n{estilo(barra, 'azul')}\n{estilo('  ' + texto, 'negrito', 'azul')}\n{estilo(barra, 'azul')}")


def secao(texto):
    print(f"\n{estilo('▶ ' + texto, 'negrito', 'ciano')}")


def ok(texto):
    print(estilo(f"✓ {texto}", 'negrito', 'verde'))


def falha(texto):
    print(estilo(f"✗ {texto}", 'negrito', 'vermelho'))


def aviso(texto):
    print(estilo(f"⚠ {texto}", 'negrito', 'amarelo'))


def info(texto):
    print(estilo(texto, 'tenue'))


def legenda():
    partes = [estilo('não-terminal', 'ciano'), estilo('TERMINAL', 'verde'),
              estilo(f'{EPSILON} = vazio', 'negrito', 'amarelo'),
              estilo(f'{FIM} = fim da entrada', 'negrito', 'magenta')]
    print('Legenda: ' + '  ·  '.join(partes))


def imprimir_quebrado(itens, sep=' ', recuo='  '):
    """Imprime uma lista de itens (texto, estilos) quebrando na largura do terminal."""
    for _, colorido in _quebrar((None, itens, sep), largura_terminal() - 1 - len(recuo)):
        print(recuo + colorido)


# --------------------------------------------------------------------------- FIRST / FOLLOW
def first_follow(g, filtro=None):
    nts = [a for a in g.nao_terminais if not filtro or a in filtro]
    if not nts:
        aviso("Nenhum dos não-terminais informados existe nesta gramática.")
        return
    grupos = [[[celula_texto(a, ('negrito', 'ciano')),
                celula_conjunto(g.first[a]),
                celula_conjunto(g.follow[a])]] for a in nts]
    imprimir_tabela(['Não-terminal', 'FIRST', 'FOLLOW'], grupos)
    legenda()


# --------------------------------------------------------------------------- tabela LL(1)
def tabela_ll1(analisador, filtro=None):
    g = analisador.g
    grupos = []
    for nt in g.nao_terminais:
        if filtro and nt not in filtro:
            continue
        por_producao = {}
        for (a, t), idx in analisador.tabela.items():
            if a == nt:
                por_producao.setdefault(idx, []).append(t)
        linhas = []
        for k, idx in enumerate(sorted(por_producao)):
            corpo = g.producoes[idx][1]
            linhas.append([
                celula_texto(nt, ('negrito', 'ciano')) if k == 0 else [],
                celula_conjunto(por_producao[idx]),
                celula_producao(corpo, prefixo=('→ ', ('tenue',))),
            ])
        if linhas:
            grupos.append(linhas)
    if not grupos:
        aviso("Nenhum dos não-terminais informados existe nesta gramática.")
        return
    imprimir_tabela(['Não-terminal', 'Se o próximo token for…', 'Aplicar a produção'], grupos)


# --------------------------------------------------------------------------- SLR(1)
def _texto_acao(a):
    return 'acc' if a[0] == 'acc' else f"{a[0]}{a[1]}"


def _estilo_acao(texto):
    if texto == 'acc':
        return ('negrito', 'verde')
    return ('verde',) if texto[0] == 's' else ('amarelo',)


def _ordem_acao(texto):
    return (0 if texto[0] == 's' else 1 if texto[0] == 'r' else 2,
            int(texto[1:]) if texto[1:].isdigit() else 0)


def tabela_slr1(analisador, estados=None):
    acoes, desvios = {}, {}
    for (e, t), a in analisador.acao.items():
        acoes.setdefault(e, {}).setdefault(_texto_acao(a), []).append(t)
    for (e, x), j in analisador.desvio.items():
        desvios.setdefault(e, []).append((x, j))

    grupos, reducoes_usadas = [], set()
    for e in range(len(analisador.estados)):
        if estados is not None and e not in estados:
            continue
        paragrafos = []
        for texto in sorted(acoes.get(e, {}), key=_ordem_acao):
            if texto[0] == 'r':
                reducoes_usadas.add(int(texto[1:]))
            terminais = sorted(acoes[e][texto], key=_ordem)
            paragrafos.append((
                (f"{texto}: ", _estilo_acao(texto)),
                [_item_simbolo(t) for t in terminais], ', '))
        itens_goto = [(f"{x}→{j}", ('ciano',)) for x, j in sorted(desvios.get(e, []))]
        goto = [(None, itens_goto, ', ')] if itens_goto else []
        grupos.append([[celula_texto(str(e), ('negrito', 'amarelo')), paragrafos, goto]])
    if not grupos:
        aviso("Nenhum dos estados informados existe (a coleção vai de 0 a "
              f"{len(analisador.estados) - 1}).")
        return
    imprimir_tabela(['Estado', 'ACTION  (sN = empilhar, rN = reduzir, acc = aceitar)',
                     'GOTO  (não-terminal→estado)'], grupos)

    if reducoes_usadas:
        secao("Legenda das reduções (rN = produção N)")
        linhas = []
        for p in sorted(reducoes_usadas):
            cab, corpo = analisador.prods[p]
            linhas.append([celula_texto(f"r{p}", ('amarelo',)),
                           celula_producao(corpo, prefixo=(f"{cab} → ", ('negrito', 'ciano')))])
        imprimir_tabela(['Código', 'Produção'], [linhas])


def _item_lr0(analisador, item):
    p, d = item
    cab, corpo = analisador.prods[p]
    simbolos = [estilo(s, *estilo_simbolo(s)) for s in corpo]
    simbolos.insert(d, estilo('•', 'negrito', 'vermelho'))
    return f"{estilo(cab, 'negrito', 'ciano')} {estilo('→', 'tenue')} {' '.join(simbolos)}"


def itens_lr0(analisador, estados=None, so_nucleo=False):
    for i, nucleo in enumerate(analisador.estados):
        if estados is not None and i not in estados:
            continue
        print(f"\n{estilo(f'I{i}', 'negrito', 'amarelo')}")
        for item in (nucleo if so_nucleo else analisador.fecho(nucleo)):
            if item in nucleo:
                print(f"    {_item_lr0(analisador, item)}")
            else:
                marca = estilo('+', 'tenue')
                print(f"  {marca} {_item_lr0(analisador, item)}")
        destinos = [(f"{x}→I{j}", estilo_simbolo(x))
                    for (e, x), j in analisador.transicoes.items() if e == i]
        if destinos:
            print(estilo('  transições:', 'tenue'))
            imprimir_quebrado(destinos, ', ', recuo='    ')


# --------------------------------------------------------------------------- tokens, passos, árvore
def tokens(lista):
    """lista: tokens sem o '$' final."""
    linhas = [[celula_texto(str(t.linha), ('tenue',)),
               celula_texto(t.classe, ('tenue',)),
               celula_texto(t.tipo, estilo_simbolo(t.tipo)),
               [(None, [(t.lexema, ('negrito',))], ' ')]] for t in lista]
    imprimir_tabela(['Linha', 'Classe (léxico)', 'Terminal (gramática)', 'Lexema'], [linhas])


def cadeia_de_tokens(lista):
    secao("Cadeia de tokens que entra no parser")
    imprimir_quebrado([_item_simbolo(t.tipo) for t in lista], ' ')


def _celula_acao(acao):
    if acao == 'ACEITAR':
        return celula_texto(acao, ('negrito', 'verde'))
    if acao == 'ERRO':
        return celula_texto(acao, ('negrito', 'vermelho'))
    if acao.startswith('empilhar'):
        return celula_texto(acao, ('verde',))
    palavras = acao.split(' ')
    if palavras[0] in ('casar', 'reduzir'):
        verbo = ('verde',) if palavras[0] == 'casar' else ('amarelo',)
        itens = [(palavras[0], ('negrito',) + verbo)] + [_item_simbolo(p) for p in palavras[1:]]
        return [(None, itens, ' ')]
    return celula_simbolos(palavras)          # LL(1): produção aplicada (expansão)


def _celula_entrada(entrada, quantos=3):
    """Próximos tokens (só os primeiros); o '…' fica colado ao último para não quebrar sozinho."""
    tokens_ = [t for t in entrada.split(' ') if t != '…']
    tem_mais = len(tokens_) < len(entrada.split(' ')) or len(tokens_) > quantos
    itens = [_item_simbolo(t) for t in tokens_[:quantos]]
    if tem_mais and itens:
        itens[-1] = (itens[-1][0] + '…', itens[-1][1])
    return [(None, itens, ' ')] if itens else []


def passos(lista, topo='esquerda'):
    """lista: tuplas (n, pilha, entrada, ação). topo: lado em que o topo da pilha aparece.
    Cada passo é um grupo, então uma linha separadora o isola do seguinte."""
    grupos = [[[celula_texto(str(n), ('tenue',)),
                celula_simbolos(pilha.split(' ')),
                _celula_entrada(entrada),
                _celula_acao(acao)]] for n, pilha, entrada, acao in lista]
    imprimir_tabela(['Passo', f'Pilha (topo à {topo})', 'Próximos tokens', 'Ação'], grupos)


_RE_PREFIXO_ARVORE = re.compile(r"^([│├└─ ]*)(.*)$")


def arvore(linhas):
    for linha in linhas:
        prefixo, rotulo = _RE_PREFIXO_ARVORE.match(linha).groups()
        if "  '" in rotulo:
            simbolo, lexema = rotulo.split("  '", 1)
            texto = f"{estilo(simbolo, 'verde')} {estilo(chr(39) + lexema, 'negrito')}"
        elif rotulo.endswith(f" → {EPSILON}"):
            simbolo = rotulo[:-len(f" → {EPSILON}")]
            texto = f"{estilo(simbolo, 'ciano')} {estilo('→', 'tenue')} {estilo(EPSILON, 'negrito', 'amarelo')}"
        else:
            texto = estilo(rotulo, 'ciano')
        print(estilo(prefixo, 'tenue') + texto)
