# Interação direta

Objetos existentes sempre têm prioridade sobre a criação. Depois de desenhar, o objeto é selecionado e a ferramenta volta para **Selecionar**; marque **Manter ferramenta** para repetir criações.

## Seleção e transformação

- Clique seleciona e arraste dentro para mover.
- `Shift+clique` adiciona/remove da seleção; `Ctrl+A` seleciona tudo; arraste no vazio para marquee.
- As oito alças redimensionam cantos ou lados. `Shift` preserva proporção, `Alt` redimensiona pelo centro e `Ctrl` ignora snap.
- Nas áreas externas das quatro quinas, o cursor circular indica rotação livre; `Shift` encaixa em 15°. O pivô central aparece somente enquanto o usuário gira.
- O menu **Editar → Transformar** oferece 90° direita/esquerda, 180° e flips.
- **Alinhar e distribuir** funciona com duas ou mais seleções.

Um gesto de ponteiro completo corresponde a um único Undo.

## Paths e vértices

Duplo clique ou **Editar vértices** entra no modo de vértices; arraste pontos e pressione `Esc` para sair. O bounding discreto e as zonas de rotação das quinas continuam disponíveis: girar a forma inteira não encerra a edição e os vértices reaparecem imediatamente. Em paths/polígonos, `Delete` remove o vértice ativo quando a geometria continuar válida.

`Enter` finaliza um path. Aproximar o cursor do primeiro ponto destaca **Fechar caminho**. Um path aberto aceita stroke; depois de **Fechar caminho**, ele pode receber fill pelo inspetor ou pela ferramenta **Balde**. O balde nunca executa flood fill raster.

## Navegação e cores

Use **Mão** (`H`) ou Espaço+arrastar para pan. **Zoom** (`Z`) aumenta com clique e diminui com `Shift+clique`; a roda continua aproximando ao redor do cursor. **Conta-gotas** (`C`) copia fill e stroke de um objeto sem rasterizar nem alterar a cena.
