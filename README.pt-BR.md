# Rebobina

[English](README.md) · **Português**

Um player de áudio e vídeo para Linux que **toca ao contrário** e vai de **0.1x a 10x**.
Feito em Python, GTK 3 e libmpv.

![Rebobina tocando um vídeo com a playlist aberta](docs/video.png)
![Rebobina tocando um áudio](docs/audio.png)

## O que ele faz

**Reprodução**
- Áudio e vídeo, em todos os formatos que o libmpv do seu sistema suporta
- Tocar / pausar, barra de progresso com tempo atual e total, anterior / próximo
- Velocidade de 0.1x a 10x numa barra logarítmica (1x no meio), mantendo o tom,
  com botão `1x` para voltar ao normal
- Reprodução ao contrário: áudio e vídeo voltam, e pausa, velocidade e barra continuam
  funcionando. Cada clique no botão volta a velocidade para 1x
- Barra de volume e mudo

**Playlist**
- Painel lateral que você mostra ou esconde, com a faixa atual destacada; um clique toca
- Abrindo um arquivo só, entram os áudios e vídeos da pasta, em ordem natural
- Abrindo ou arrastando vários, entram só esses

**Janela**
- Abrir por botão, arrastar e soltar ou duplo clique no gerenciador de arquivos
- Instância única: abrir outro arquivo usa a mesma janela
- Tela cheia; o cursor some após 2 s
- Capa do álbum (embutida, ou `cover.jpg` na pasta)
- O seletor de arquivos reabre na pasta do último áudio
- Tema escuro e layout compacto em janelas estreitas

## Atalhos

| Tecla | Ação |
|---|---|
| Espaço | tocar / pausar |
| ← → | voltar / avançar 5 s |
| ↑ ↓ | volume |
| `[` `]` | velocidade |
| Backspace | velocidade 1x |
| M | mudo |
| R | inverter o sentido |
| N / P | próximo / anterior |
| L | mostrar / esconder a playlist |
| F ou duplo clique | tela cheia |
| Esc | sair da tela cheia |
| Ctrl+O / Ctrl+Q | abrir / fechar |

## Instalar

Testado no Linux Mint 22.3 (XFCE, X11). Deve funcionar no Ubuntu 24.04 e em outros
sistemas baseados em Debian, mas isso ainda não foi testado; relatos são bem-vindos.

```sh
sudo apt install git python3-gi gir1.2-gtk-3.0 python3-mpv
git clone https://github.com/hugoharoldo/rebobina.git
cd rebobina
./install.sh
```

O `install.sh` instala só para o seu usuário (sem `sudo`) e **torna o Rebobina o programa
padrão para MP4 e arquivos de áudio** (MP3, M4A, AAC, FLAC, OGG, Opus, WAV, WMA, AIFF).
Os outros formatos de vídeo continuam com o programa atual.

Para experimentar sem instalar: `python3 rebobina.py arquivo.mp4`

Para atualizar: `git pull && ./install.sh`

Para remover e voltar aos programas anteriores: `./uninstall.sh`

## Limitações conhecidas

- Voltar um vídeo exige muito do processador. Em 720p acompanhou na máquina de teste
  (4 núcleos); em 1080p ficou um pouco atrás, e 1080p com poucos quadros-chave
  (um a cada 8 s) trava bastante.
- O vídeo é embutido numa janela X11. No Wayland ele pede o XWayland, o que não foi testado.
- Máquinas sem aceleração de vídeo não foram testadas.

## Como contribuir

Relatos de erro, ideias e pull requests são bem-vindos. Veja
[CONTRIBUTING.pt-BR.md](CONTRIBUTING.pt-BR.md) e as
[issues abertas](https://github.com/hugoharoldo/rebobina/issues).

## Licença

Copyright © 2026 Hugo Haroldo

O Rebobina é software livre: você pode redistribuir e/ou modificar sob os termos da GNU
General Public License, versão 3 ou (a seu critério) qualquer versão posterior.
Ele não tem nenhuma garantia. Veja [LICENSE](LICENSE).

### Dependências

São instaladas pela sua distribuição e não fazem parte deste repositório.

| Componente | Licença |
|---|---|
| [python-mpv](https://github.com/jaseg/python-mpv) | GPL-2.0 ou posterior, ou LGPL-2.1 ou posterior |
| [mpv / libmpv](https://mpv.io) | GPL-2.0 ou posterior (LGPL-2.1 ou posterior em algumas compilações) |
| [GTK 3](https://www.gtk.org) | LGPL-2.0 ou posterior |
| [PyGObject](https://pygobject.gnome.org) | LGPL-2.1 ou posterior |

Os ícones vêm do tema do sistema e os codecs, do FFmpeg do sistema.
