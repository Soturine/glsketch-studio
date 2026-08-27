# Arquitetura

## Identidade da aplicação

`glsketch.version` é a fonte única da versão consumida pelo Hatch, título e About. `ui.branding` resolve os assets empacotados e configura uma identidade estável na taskbar do Windows. Nenhuma atualização de título cria subprocesso Git.

O `Scene` é a fonte de verdade. Objetos de domínio não importam Qt: a interface adapta o modelo para um `OpenGLCanvas` baseado em `QOpenGLWidget`, e toda geometria visível é emitida por PyOpenGL. Persistência e geração de código consomem o mesmo modelo.

```text
QOpenGLWidget/PyOpenGL ← Scene → Gerador Legacy PyOpenGL → Editor
                           ↕
                    Projeto .glsketch
```

PySide6 organiza janela, menus, editor, propriedades e layers. O canvas usa `initializeGL`, `resizeGL` e `paintGL`; grid, eixos, formas, seleção e imagens de referência são renderizados com OpenGL imediato. Hit testing, drag, resize, edição de vértices, zoom, pan e snap são cálculos Python sobre o modelo, sem `QGraphicsScene`, `QGraphicsItem` ou `QPainter` como renderer geométrico.

Transformações usam o centro dos bounds como pivô. O renderer e o gerador emitem a sequência `translate(center) → rotate/scale → translate(-center)`, enquanto o parser reconhece o par de translações sem deslocar a geometria. Cada gesto altera o Scene Model continuamente, mas só cria um checkpoint ao soltar o ponteiro.

A interação de rotação é descoberta por zonas externas às quatro quinas do bounding box. O cursor circular é Qt, mas o arco de indicação e o pivô transitório são overlays OpenGL; nenhum controle geométrico persistente é desenhado pelo chrome da aplicação.

A seleção pertence ao adapter do canvas e pode conter vários IDs; o Scene continua sendo a fonte de verdade. Paths fechados usam `GL_TRIANGLES`/`GL_POLYGON` para o interior e `GL_LINE_LOOP` somente para a borda.

Imagens de referência são carregadas por `QImage` apenas como dados de pixels e enviadas a texturas com `glTexImage2D`; não entram na geometria nem no código exportado.

O pacote é separado em `domain`, `ui`, `codegen`, `parsing`, `persistence` e `commands`. Essa fronteira permite testar geometria e sincronização sem iniciar uma interface gráfica. Consulte [sincronização bidirecional](bidirectional-sync.md) e [subconjunto OpenGL](supported-opengl.md).

O Modo Aula adiciona templates de código sobre a mesma fronteira segura: o editor carrega texto Legacy OpenGL, o parser AST reconhece blocos suportados e preserva callbacks externos, e o Preview executa somente em subprocesso. O exemplo 3D não altera nem duplica o Scene Model 2D.
