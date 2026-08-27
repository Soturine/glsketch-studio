# UI/UX da v1.3.0

O GLSketch usa um tema claro consistente inspirado na simplicidade de editores de desenho, sem copiar seus assets ou transformar o produto em uma suíte gráfica complexa.

## Organização

- A toolbox agrupa navegação, formas, desenho e edição em ordem de uso.
- O canvas é a região dominante e os splitters permitem ajustar as laterais.
- O **Código OpenGL** permanece visível à direita, como parte central do fluxo educacional.
- Posição, tamanho, rotação, cores, espessura e vértices ficam na faixa contextual; opções menos frequentes ficam na aba **Propriedades** do painel direito.
- A toolbar contextual reúne grade, snap, zoom e transformações.
- Layers comunicam visibilidade e lock por símbolo, texto acessível e tooltip, além de reorder, rename, duplicate e delete.

## Feedback

Objetos selecionados exibem oito handles. As zonas externas das quinas usam cursor circular e o pivô só aparece durante a rotação. Cursores distinguem mover, resize, desenho e pan; status e tooltips não dependem apenas de cor. Um drag contínuo continua sendo uma única operação de undo.

A paleta de Fill/Stroke reúne cores recentes, cores básicas e **Editar cor**. Referências aparecem em seção própria e nunca se confundem com objetos OpenGL. Sem seleção, a barra contextual desativa elegantemente os campos geométricos; o canvas continua dominando o workspace.

## Branding

A raposa original identifica janela, taskbar, executável, About, README e screenshots. A identidade pública do aplicativo é **Soturine**. O título mostra versão, nome do projeto e `*` quando há alterações não salvas.
