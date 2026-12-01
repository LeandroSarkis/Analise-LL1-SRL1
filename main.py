"""Executa o scanner + analisadores sintáticos LL(1) e SLR(1).

Exemplos:
    python main.py                      # usa o código de exemplo de lexico.py
    python main.py programa.c           # analisa um arquivo
    python main.py -a ll1 --passos      # só LL(1), mostrando a pilha passo a passo
    python main.py --first-follow --nt expressao,comando   # FIRST/FOLLOW só de alguns não-terminais
    python main.py --tokens --first-follow --tabela --itens --arvore
    python main.py -a slr1 --itens --estados 0-3           # só os estados I0..I3
    python main.py -a slr1 --itens --nucleo                # todos os estados, só o núcleo
    python main.py --exportar saida     # grava as tabelas e os passos (casamento) em CSV
"""
import argparse
import csv
import os
import sys

import visual as vis
from comum import ErroSintatico, arvore_para_linhas, contar_simbolo
from gramatica import Gramatica
from analisador_ll1 import AnalisadorLL1
from analisador_slr1 import AnalisadorSLR1
from fluxo_tokens import tokenizar

PASTA = os.path.dirname(os.path.abspath(__file__))


def lista_nt(texto):
    """'expressao, comando' -> {'expressao', 'comando'}"""
    return {x.strip() for x in texto.split(',') if x.strip()}


def lista_estados(texto):
    """'0-3,10' -> {0, 1, 2, 3, 10}"""
    estados = set()
    try:
        for parte in texto.split(','):
            parte = parte.strip()
            if '-' in parte:
                a, b = parte.split('-', 1)
                estados.update(range(int(a), int(b) + 1))
            elif parte:
                estados.add(int(parte))
    except ValueError:
        raise argparse.ArgumentTypeError("use números e intervalos, ex.: 0-3,10")
    return estados


def exportar_passos(analisador, tokens, caminho):
    """Grava a tabela de casamento (passo, pilha, entrada, ação) completa, sem truncar."""
    completos = []
    analisador.passos_completos = True
    try:
        analisador.analisar(tokens, completos)
    except ErroSintatico:
        pass                       # os passos até o erro (inclusive a linha ERRO) também são gravados
    finally:
        analisador.passos_completos = False
    with open(caminho, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['Passo', 'Pilha', 'Entrada', 'Ação'])
        w.writerows(completos)


def verificar_main(arvore):
    total = contar_simbolo(arvore, 'MAIN')
    if total == 1:
        vis.ok("bloco principal 'main' encontrado")
    else:
        vis.aviso(f"aviso semântico: esperado 1 função main, encontradas {total}")


def executar(nome, tokens, args):
    ll1 = nome == 'LL(1)'
    g = Gramatica.de_arquivo(os.path.join(PASTA, 'gramaticas', 'll1.txt' if ll1 else 'slr1.txt'))
    analisador = AnalisadorLL1(g) if ll1 else AnalisadorSLR1(g)
    vis.titulo(f"ANALISADOR SINTÁTICO {nome}")
    print(f"Gramática: {len(g.producoes)} produções  ·  {len(g.nao_terminais)} não-terminais  ·  "
          f"{len(g.terminais)} terminais")

    if args.first_follow:
        vis.secao("Conjuntos FIRST e FOLLOW")
        vis.first_follow(g, args.nt)

    if ll1:
        print(f"Tabela LL(1): {len(analisador.tabela)} células preenchidas")
        if analisador.conflitos:
            vis.falha(f"A gramática NÃO é LL(1): {len(analisador.conflitos)} conflito(s)")
            for c in analisador.conflitos:
                print("  -", analisador.descrever_conflito(c))
            return 2
        vis.ok("Sem conflitos: a gramática é LL(1)")
    else:
        print(f"Coleção canônica LR(0): {len(analisador.estados)} estados")
        if analisador.conflitos:
            vis.falha(f"A gramática NÃO é SLR(1): {len(analisador.conflitos)} conflito(s)")
            for c in analisador.conflitos:
                print("  -", analisador.descrever_conflito(c))
            return 2
        vis.ok("Sem conflitos: a gramática é SLR(1)")
        if args.itens:
            vis.secao("Itens LR(0)  ('+' = item adicionado pelo fecho; • = posição do ponto)")
            vis.itens_lr0(analisador, args.estados, args.nucleo)

    if args.tabela:
        if ll1:
            vis.secao("Tabela de análise LL(1)")
            vis.tabela_ll1(analisador, args.nt)
        else:
            vis.secao("Tabela de análise SLR(1) — ACTION / GOTO")
            vis.tabela_slr1(analisador, args.estados)

    if args.exportar:
        os.makedirs(args.exportar, exist_ok=True)
        caminho = os.path.join(args.exportar, 'tabela_ll1.csv' if ll1 else 'tabela_slr1.csv')
        analisador.exportar_csv(caminho)
        print(f"Tabela exportada para {caminho}")
        caminho = os.path.join(args.exportar, 'passos_ll1.csv' if ll1 else 'passos_slr1.csv')
        exportar_passos(analisador, tokens, caminho)
        print(f"Tabela de casamento (passos) exportada para {caminho}")

    passos = [] if args.passos else None
    topo = 'esquerda' if ll1 else 'direita'
    try:
        arvore = analisador.analisar(tokens, passos)
    except ErroSintatico as erro:
        if passos:
            vis.secao("Execução passo a passo")
            vis.passos(passos, topo)
        print()
        vis.falha(str(erro))
        return 1

    if passos:
        vis.secao("Execução passo a passo")
        vis.passos(passos, topo)
    print()
    vis.ok("ANÁLISE SINTÁTICA CONCLUÍDA COM SUCESSO — entrada aceita")
    verificar_main(arvore)
    if args.arvore:
        vis.secao("Árvore de derivação")
        vis.arvore(arvore_para_linhas(arvore))
    return 0


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('arquivo', nargs='?', help='código-fonte a analisar (padrão: exemplo do lexico.py)')
    ap.add_argument('-a', '--analisador', choices=['ll1', 'slr1', 'ambos'], default='ambos')
    ap.add_argument('--tokens', action='store_true', help='mostra a cadeia de tokens')
    ap.add_argument('--first-follow', action='store_true', help='mostra FIRST e FOLLOW')
    ap.add_argument('--tabela', action='store_true', help='mostra a tabela de análise')
    ap.add_argument('--itens', action='store_true', help='mostra os itens LR(0) (SLR)')
    ap.add_argument('--nucleo', action='store_true',
                    help='com --itens, mostra só o núcleo de cada estado (sem os itens do fecho)')
    ap.add_argument('--passos', action='store_true', help='mostra pilha/entrada/ação passo a passo')
    ap.add_argument('--arvore', action='store_true', help='imprime a árvore de derivação')
    ap.add_argument('--exportar', metavar='PASTA',
                    help='grava em CSV as tabelas de análise e a tabela de casamento (passos) do programa analisado')
    ap.add_argument('--nt', type=lista_nt, metavar='A,B,...',
                    help='limita FIRST/FOLLOW e a tabela LL(1) a estes não-terminais (separados por vírgula)')
    ap.add_argument('--estados', type=lista_estados, metavar='0-3,10',
                    help='limita os itens LR(0) e a tabela SLR(1) a estes estados')
    cor = ap.add_mutually_exclusive_group()
    cor.add_argument('--sem-cor', action='store_true', help='desliga as cores (útil ao redirecionar a saída)')
    cor.add_argument('--cor', action='store_true', help='força as cores mesmo fora de um terminal')
    args = ap.parse_args()
    vis.configurar_cor('nunca' if args.sem_cor else 'sempre' if args.cor else 'auto')

    if args.arquivo:
        with open(args.arquivo, encoding='utf-8') as f:
            codigo = f.read()
    else:
        from lexico import codigo_fonte as codigo

    vis.titulo("ANALISADOR LÉXICO")
    try:
        tokens = tokenizar(codigo)
    except SyntaxError as erro:
        vis.falha(str(erro))
        return 1
    print(f"{len(tokens) - 1} tokens reconhecidos")
    if args.tokens:
        vis.secao("Tokens: classe do léxico → terminal da gramática")
        vis.tokens(tokens[:-1])
        vis.cadeia_de_tokens(tokens)

    codigos = []
    if args.analisador in ('ll1', 'ambos'):
        codigos.append(executar('LL(1)', tokens, args))
    if args.analisador in ('slr1', 'ambos'):
        codigos.append(executar('SLR(1)', tokens, args))
    return max(codigos)


if __name__ == '__main__':
    sys.exit(main())
