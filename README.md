# GLSketch Studio

<p align="center">
  <img src="src/glsketch/resources/icons/glsketch.svg" width="96" alt="Raposa do GLSketch Studio">
</p>

**Desenhe visualmente ↔ gere e edite OpenGL.** O GLSketch Studio v1.3.0 combina a facilidade de um editor de desenho com código Python/PyOpenGL atualizado nos dois sentidos. Tanto o canvas quanto a exportação usam OpenGL imediato no estilo da disciplina.

![GLSketch Studio com canvas OpenGL, ferramentas, propriedades, layers e código sincronizado](docs/assets/glsketch-studio.png)

## Recursos

- Canvas `QOpenGLWidget + PyOpenGL` com seleção prioritária, marquee, oito alças de resize, rotação central, zoom e pan.
- Lápis livre, linha, retângulo, quadrado, triângulo, círculo/elipse, estrela, polígono e texto.
- Identidade própria com raposa, versão visível, About com autoria Soturine e acabamento claro profissional.
- Toolbox com ícones próprios, Mão, Zoom, formas, desenho, Balde e Conta-gotas vetorial.
- Workspace inspirado em editores de desenho: layers à esquerda, propriedades rápidas sobre o canvas e código OpenGL sempre visível à direita.
- Multi-seleção, alinhamento/distribuição, flip, giros 90°/180° e edição direta de vértices.
- Paths abertos/fechados e balde vetorial; preenchimento e borda permanecem geometria OpenGL.
- Código Legacy OpenGL editável com sincronização bidirecional após debounce.
- Parser AST seguro, diagnósticos e preservação da última cena válida.
- Projetos JSON versionados em `.glsketch`.
- Exportação completa, função `Desenha()` ou seleção, com código limpo/marcado e coordenadas int/float.
- Preview GLUT controlável em subprocesso isolado.
- Layers, imagem de referência em textura OpenGL, undo/redo, clipboard e templates.
- Modo Aula com animação, teclado/mouse, texto bitmap, menus GLUT, duas viewports e exemplo 3D experimental.
- Paleta rápida com cores recentes e suporte às sete fontes bitmap GLUT na ferramenta Texto.

## Instalação mais fácil no Windows

### Sem instalar Python

Baixe `GLSketchStudio-Windows-x64.zip` na [Release v1.3.0](https://github.com/Soturine/glsketch-studio/releases/tag/v1.3.0), extraia a pasta e abra `GLSketchStudio.exe`.

### A partir do código-fonte

Com Python 3.12+ instalado, dê dois cliques em **`run-windows.cmd`**. Na primeira execução ele cria o ambiente isolado e instala automaticamente PySide6, PyOpenGL e as demais dependências. Depois, o mesmo arquivo abre o aplicativo imediatamente.

### Instalação manual no PowerShell

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install hatchling editables
pip install -e .
python -m glsketch
```

No Prompt de Comando, ative com `.venv\Scripts\activate.bat`. Em Linux/macOS, use `python3 -m venv .venv`, `source .venv/bin/activate` e os mesmos comandos `pip`/`python`.

## Uso

1. Escolha uma forma e arraste; a criação seleciona o objeto e retorna à ferramenta Seleção.
2. Arraste dentro para mover e use qualquer uma das oito alças para redimensionar. Para girar, aproxime o cursor do lado externo de uma quina até aparecer a seta circular; o pivô surge somente durante o gesto.
3. Escolha preenchimento/borda e cores nas propriedades.
4. Veja o código à direita; altere `glColor3f`, `glVertex2f` ou transformações para atualizar o desenho.
5. Salve `.glsketch`, exporte `.py` ou abra o Preview OpenGL.

Código temporariamente inválido mostra diagnóstico sem apagar a cena. O parser nunca usa `eval`/`exec`.

Consulte [Modo Aula](docs/classroom-mode.md), [interação](docs/interaction.md), [UI/UX](docs/ui-ux.md), [instalação Windows](docs/windows-installation.md), [atalhos](docs/shortcuts.md), [arquitetura](docs/architecture.md), [sincronização](docs/bidirectional-sync.md), [OpenGL suportado](docs/supported-opengl.md), [gerador](docs/code-generator.md), [formato](docs/project-format.md) e [roadmap](docs/roadmap.md).

## Exemplos

- [Casa básica](examples/casa/README.md)
- [Formas básicas](examples/formas_basicas/README.md)
- [Lagoinha-SP](examples/lagoinha_sp/README.md) — estrutura vazia, aguardando referência oficial confirmada.
- [Bandeira animada](examples/bandeira_animada/README.md)
- [Interação com teclado e mouse](examples/interacao_teclado_mouse/README.md)
- [Duas viewports](examples/duas_viewports/README.md)
- [Texto e coordenadas do mouse](examples/texto_mouse/README.md)
- [Menu GLUT](examples/menu_glut/README.md)
- [3D básico experimental](examples/3d_basico/README.md)

## Desenvolvimento

```powershell
pip install -e ".[dev]"
ruff check .
pytest
```

O código usa `src/glsketch`, com módulos separados para domínio, UI, geração, parsing, persistência e histórico. Veja [CONTRIBUTING.md](CONTRIBUTING.md).

Licenciado sob [MIT](LICENSE).
