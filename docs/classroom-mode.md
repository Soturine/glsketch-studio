# Modo Aula / Legacy OpenGL

O **Modo Aula** reúne exemplos pequenos, editáveis e executáveis no estilo das aulas de OpenGL imediato. Cada exemplo é carregado no painel de código e usa o mesmo Preview OpenGL isolado; o parser continua baseado em AST e nunca executa o texto dentro do processo principal.

| Conteúdo da aula | GLSketch | Código gerado/exemplo | Status |
|---|---|---|---|
| Primitivas 2D | editor e Inserir → Primitiva OpenGL | `glBegin` / `glVertex2f` | suportado |
| Transformações | propriedades e canvas | `glTranslatef` / `glRotatef` / `glScalef` | suportado |
| Animação | Bandeira animada | `glutTimerFunc` / `glutPostRedisplay` | suportado |
| Teclado | Interação — teclado e mouse | `glutKeyboardFunc` / `glutSpecialFunc` | suportado |
| Mouse | Interação — teclado e mouse | `glutMouseFunc` | suportado |
| Movimento do mouse | exemplos de interação e texto | `glutMotionFunc` / `glutPassiveMotionFunc` | suportado |
| Texto | ferramenta Texto e exemplo | `glRasterPos2f` / `glutBitmapCharacter` | suportado |
| Menus | Menu GLUT | `glutCreateMenu` / submenus | suportado |
| Duas viewports | exemplo dedicado | `glViewport` | suportado como exemplo |
| 3D | exemplo isolado | `gluPerspective` / `gluLookAt` | experimental |
| Luz | exemplos futuros | `glLight*` | roadmap |

## Como usar

Abra **Modo Aula** e escolha um exemplo. O código integral aparece à direita e o botão **Preview OpenGL** executa esse texto em subprocesso. Blocos 2D marcados continuam sincronizáveis com a cena; callbacks, timers e configuração GLUT ficam preservados como código externo.

Os exemplos verificados no repositório ficam em `examples/`: `bandeira_animada`, `interacao_teclado_mouse`, `duas_viewports`, `texto_mouse`, `menu_glut` e `3d_basico`.

## Limites intencionais

- Animação e eventos são templates didáticos, não uma game engine.
- O exemplo 3D tem preview e parâmetros legíveis, mas permanece separado do canvas 2D.
- Iluminação não possui UI parcial; fica documentada no roadmap até poder ser entregue integralmente.
- O exportador comum da cena continua usando somente `OpenGL.GL`, `OpenGL.GLU` e `OpenGL.GLUT` como bibliotecas gráficas.
