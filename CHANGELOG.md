# Changelog

Formato inspirado em [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) e versionamento SemVer.

## [1.3.0] - 2026-08-27

### Added

- Modo Aula com exemplos editáveis de animação, teclado/mouse, duas viewports, texto bitmap, menus GLUT e 3D básico experimental.
- Primitivas acadêmicas avançadas `GL_POINTS`, `GL_TRIANGLE_STRIP` e `GL_QUAD_STRIP` em **Inserir → Primitiva OpenGL**, com renderer, codegen e parser.
- Sete fontes bitmap GLUT selecionáveis para objetos de texto, preservadas no round-trip.
- Paleta de Fill/Stroke com cores rápidas, recentes e seletor personalizado.
- Seção de Referências separada das camadas, com visibilidade, configuração e remoção.

### Changed

- Barra contextual usa rótulos compactos e desabilita controles geométricos quando não há seleção.
- Painel de código informa “Código válido” de forma discreta e o Preview executa o código editável atual em subprocesso.
- Camadas usam um delegate consistente com olho, swatch, nome e cadeado.

### Security

- Templates acadêmicos continuam analisados por AST; somente o Preview isolado pode executar o código editável.

### Known limitations

- O exemplo 3D é experimental e isolado; o canvas principal permanece exclusivamente 2D.
- Iluminação OpenGL permanece no roadmap e não possui controles incompletos na interface.

## [1.2.1] - 2026-08-27

### Fixed

- Hit testing usa coordenadas reais antes do snap, tornando rotação, resize, vértices, seleção, Balde e Conta-gotas determinísticos com a grade ligada.
- Cursor circular e clique nas quinas agora iniciam o mesmo gesto de rotação; `Shift` encaixa em 15°, `Esc` restaura o estado e o release cria um único undo.
- Olho e cadeado das camadas são controles funcionais com zonas de clique próprias; visibilidade permanece no projeto e objetos ocultos deixam de renderizar e receber hit test.
- Balde vetorial e Conta-gotas usam o alvo real sob o cursor e atualizam cena, código, histórico, cor atual e feedback HEX.
- Texturas de referência ficam atrás e não interativas, com matriz/estado OpenGL isolados, cache por arquivo e descarte de texturas removidas.

## [1.2.0] - 2026-08-27

### Added

- Identidade visual original com ícone de raposa em SVG, PNG e ICO.
- Versão centralizada no título, About e packaging; About apresenta autoria Soturine e runtime.
- Ferramentas Mão, Zoom e Conta-gotas vetorial com ícones e tooltips.
- Rotação livre por cursor circular nas quinas externas, inclusive durante a edição de vértices.

### Changed

- Código OpenGL permanece visível à direita em abas com as propriedades avançadas; propriedades frequentes ficam na faixa sobre o canvas.
- Toolbox vertical, toolbar contextual, swatches e layers receberam hierarquia visual e ações mais claras.
- Preview OpenGL, Grade, Snap, Girar e Espelhar receberam ícones próprios e estados visíveis.
- PyInstaller inclui os assets e aplica o ícone ao executável e à taskbar do Windows.

### Fixed

- Girar durante vertex edit não encerra o modo e continua gerando apenas uma entrada de undo.
- Pivô deixou de aparecer permanentemente; agora surge somente durante o gesto de rotação.
- Balde aplica preenchimento em formas fechadas e Conta-gotas separa fill (clique esquerdo) de stroke (clique direito), ambos com feedback.
- Título identifica projeto aberto e alterações não salvas sem executar subprocessos Git.

### Known limitations

- Tema escuro permanece preparado para uma versão futura; a v1.2.0 entrega o tema claro.
- Python arbitrário continua preservado como texto e nunca é executado pelo parser AST seguro.

## [1.1.0] - 2026-08-27

### Added

- Seleção automática e prioritária, marquee e multi-seleção com `Shift`.
- Bounding box profissional com oito alças, rotação livre e snap angular de 15°.
- Resize proporcional/central, nudge por teclado, giros, flips, alinhamento e distribuição.
- Paths abertos/fechados, fechamento inteligente e balde de preenchimento vetorial.
- Inspetor lateral, toolbar contextual, controles de layers, zoom visível e diálogo Sobre.

### Changed

- Rotação e escala usam o centro do objeto no canvas e no código OpenGL gerado.
- `run-windows.cmd` garante instalação editável e executa imediatamente o `src` atual.
- Um gesto contínuo de move/resize/rotação/vértice gera somente um checkpoint de undo.

### Fixed

- Clicar em objeto existente com ferramenta de forma ativa não cria geometria acidental.
- `GL_LINE_LOOP` representa contorno; preenchimento fechado usa polígono ou triangulação.

## [1.0.0] - 2026-08-20

### Changed

- Renderer principal migrado de QGraphics para `QOpenGLWidget + PyOpenGL`.
- Grid, primitivas, seleção e overlays agora são desenhados em OpenGL imediato.
- Imagens de referência agora são texturas OpenGL.

### Added

- Testes de conformidade para canvas e exportação exclusivamente OpenGL.
- Lápis livre, quadrado, círculo, estrela e texto posicionado no canvas.
- Preenchimento/borda opcionais, cores separadas e espessura.
- Resize por alça e deformação por vértices.
- Templates, exemplos e preview controlável em subprocesso.
- Launcher Windows com instalação automática e workflow de pacote portátil.
- Opções de escopo, marcadores, comentários e coordenadas na exportação.
- Testes de UI, performance com 500 objetos e projetos de exemplo.
- Paleta premium com ícones vetoriais próprios para todas as ferramentas.

### Fixed

- Round-trip de texto, polígonos côncavos e estilos de forma.
- Seleção do canvas OpenGL agora atualiza propriedades e bloco de código.
- Estrelas orientadas corretamente e trianguladas no canvas e no código gerado.

### Known limitations

- Python arbitrário permanece somente código e nunca é executado pelo parser.
- Autosave/recovery não sobrescreve projetos: a v1 prioriza salvamento explícito confiável.
- O editor numérico configura a imagem de referência mais recentemente importada.

## [0.3.0] - 2026-08-20

### Added

- Editor de código com numeração de linhas e destaque de sintaxe.
- Parser seguro baseado em AST para OpenGL imediato suportado.
- Sincronização código → cena com debounce de 350 ms.
- Diagnósticos por severidade, linha e coluna.
- Seleção sincronizada entre blocos de código e objetos.
- Testes de round-trip para formas, cores, layers e transformações.

### Changed

- Atualizações visuais preservam texto externo aos blocos GLSketch.
- Código temporariamente inválido mantém a última cena válida.

### Known limitations

- Python arbitrário permanece somente código e nunca é executado pelo parser.

## [0.2.0] - 2026-08-20

### Added

- Polígonos, linhas contínuas/fechadas e texto.
- Triangulação determinística de polígonos côncavos na exportação.
- Undo/redo, copiar, colar e duplicar com novos IDs.
- Imagens de referência não exportáveis.
- Controles numéricos de posição, rotação, escala, visibilidade e bloqueio.
- Reordenação de camadas e alternância de grid/snap.

### Changed

- Canvas e histórico agora tratam edições visuais como transações da cena.

### Known limitations

- Edição direta do código chega na v0.3.0.

## [0.1.0] - 2026-08-20

### Added

- Modelo de cena independente da UI.
- Canvas Qt com linha, retângulo, triângulo e elipse, seleção, movimento, zoom, grid e snap.
- Geração em tempo real de código Legacy OpenGL.
- Formato `.glsketch`, abrir, salvar e exportar `.py`.
- Layers, propriedades básicas, duplicação e preview em subprocesso.
- Testes unitários e CI em Windows e Linux.

### Known limitations

- O editor de código é somente leitura nesta milestone.
- Undo/redo e ferramentas avançadas chegam nas milestones seguintes.
