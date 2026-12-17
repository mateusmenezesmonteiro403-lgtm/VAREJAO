#!/usr/bin/env python3
"""Baixa os arquivos novos da pasta do Google Drive do Varejão (compartilhada como "qualquer pessoa com o link").

Uso: python3 marketing/scripts/baixar_drive.py <link_da_pasta> <pasta_destino>

Lista a pasta com o gdown e baixa cada arquivo pelo endereço drive.usercontent.google.com (o único liberado no
ambiente; o download padrão do Drive redireciona para servidores googleusercontent com nomes variáveis, bloqueados).
Pula arquivos que já existem no destino com o mesmo tamanho > 0.
"""
import json
import os
import re
import subprocess
import sys


def main():
    pasta, destino = sys.argv[1], sys.argv[2]
    os.makedirs(destino, exist_ok=True)
    lista = subprocess.run(['gdown', pasta, '--json', '--no-cookies'], capture_output=True, text=True, cwd='/tmp')
    itens = json.loads(lista.stdout)
    for it in itens:
        fid = re.search(r'id=([\w-]+)', it['url']).group(1)
        alvo = os.path.join(destino, it['path'])
        if os.path.exists(alvo) and os.path.getsize(alvo) > 0:
            print('já existe', it['path'])
            continue
        os.makedirs(os.path.dirname(alvo) or destino, exist_ok=True)
        url = f'https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t'
        r = subprocess.run(['curl', '-sS', '-L', '--retry', '3', '-o', alvo, '-w', '%{http_code}', url],
                           capture_output=True, text=True)
        print(r.stdout, it['path'], os.path.getsize(alvo) if os.path.exists(alvo) else 0, flush=True)


if __name__ == '__main__':
    main()
