[← Scenarios](./README.md)

# Scenario 5: edit slides

Goal: change slides in the editor. Each change shows at once.

You need a deck with the state **Ready**.

## Parts of the editor

| Part | Use |
|---|---|
| Slide list, on the left | Open a slide. The menu of a thumbnail adds, moves and deletes slides. |
| Bar above the slide | **Undo**, **Redo**, **Duplicate block**, **Delete block**, **Table** and **Edit with AI**. |
| Slide, in the middle | Click a text or a table cell to edit it. Click another block to select it. |
| **Saved**, at the top right | The server has your last change. |

## Animated slides

A slide with steps shows three buttons under it: **Previous step**, **Play from start** and
**Next step**. The slide opens at its last step, so that you can edit every part of it. A click
on a block also shows the last step.

## Edit by hand

1. Point at a block of slide 1. An outline shows. Click it.

   ![A selected block](./images/05-select-block.png)

2. Click a text and change the words.

   ![A text in edit mode](./images/05-edit-text.png)

3. Click outside the text. The app saves it and shows **Saved**.

   ![The saved change](./images/05-saved.png)

4. If the slide has a table, click a cell and type. The **Table** button adds and removes rows and columns.

5. Select **Undo**, then **Redo**.

## Ask the AI

This part uses the model.

1. Click a block. Select **Edit with AI**.

2. Write the change, for example `Rút thành một câu ngắn hơn.`. Select **Apply**.

   ![The AI edit dialog](./images/05-ai-edit.png)

3. Wait some seconds. Only that block changes.

   ![The block after the AI edit](./images/05-ai-done.png)

4. To let the AI change the whole slide, click an empty part of the slide to remove the selection. Then select **Edit with AI**.

## Add and move slides

1. Point at a thumbnail. Select its three dots.

   ![The menu of a thumbnail](./images/05-slide-menu.png)

2. Select **Add slide after**. Select **Blank slide** or **Duplicate the previous slide**. Select **Add**.

   ![The add slide dialog](./images/05-add-slide.png)

3. In the same menu, select **Move up**, then **Move down**.

4. Select **Delete slide**, and confirm, to remove the new slide.

## Check

- Each change shows on the large slide and on its thumbnail. You do not reload the page.
- A pasted text has no style. Only the words stay.
- Reload the page. Your changes are still there.
- A new slide has the theme of the deck.

## If it fails

- **The deck changed elsewhere and was reloaded**: do the change again.
- **The assistant is working on this deck**: wait, then do the change again.
- **The edit was not saved and was reverted**: the server refused the slide. Try a smaller change.

## Known limits

The editor does not check the layout. A long text can leave its box. Use **Edit with AI** to correct it.
