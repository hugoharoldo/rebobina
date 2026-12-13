# Como contribuir com o Rebobina

[English](CONTRIBUTING.md) · **Português**

Obrigado por ajudar. Issues e pull requests podem ser em português ou inglês.

## Formas de ajudar

- Relatar um erro, ou confirmar um no seu sistema
- Testar em outra distribuição, no Wayland ou sem aceleração de vídeo
- Pegar uma issue com a etiqueta `good first issue` ou `help wanted`
- Dúvidas e ideias vão em [Discussions](https://github.com/hugoharoldo/rebobina/discussions)

## Desenvolvimento

```sh
sudo apt install python3-gi gir1.2-gtk-3.0 python3-mpv
python3 rebobina.py caminho/do/arquivo.mp3
python3 -m unittest
```

Tudo está em `rebobina.py`: funções auxiliares no começo (testadas em `test_rebobina.py`),
a janela em `PlayerWindow`, o CSS em `STYLE`.

Para ter em mente:
- O vídeo é uma janela X11 nativa; não dá para desenhar widgets GTK por cima dele.
- O CSS do GTK 3 não é o da web: o layout é feito no código.
- Os controles não recebem foco do teclado, para os atalhos continuarem funcionando.
- Os textos da interface são em português.

## Pull requests

1. Faça um fork e crie um branch a partir de `main`.
2. Uma mudança por pull request.
3. Inclua um teste quando houver lógica testável sem janela.
4. Rode `python3 -m unittest` e experimente a mudança no app.
5. Diga o que testou e em qual sistema.

Ao contribuir, você concorda que sua contribuição é licenciada sob
[GPL-3.0-or-later](LICENSE). Não há contrato de cessão (CLA). Envie apenas código que você
tem o direito de licenciar assim.

## Convivência

Seja respeitoso e presuma boa-fé. Assédio, ataques pessoais e publicação de dados privados
de outras pessoas não são aceitos; o mantenedor pode remover o conteúdo e bloquear quem
publicar. Para denunciar abuso em particular, use a opção "Report content" do GitHub.
