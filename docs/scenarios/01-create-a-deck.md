[← Scenarios](./README.md)

# Scenario 1: create a deck

Goal: make an empty deck and see that the app opens it. This scenario does not use the model.

## Steps

1. Open `http://localhost:5173`. The page shows **Your decks**.

   ![The start page with no deck](./images/01-start-page.png)

2. Select **New deck**. You do not type a name.

3. Wait for the project page. The address changes to `/projects/<id>`.

   ![A new deck with an empty chat](./images/01-new-deck.png)

## Check

- The page opens at once. No dialog asks for a name.
- The header shows an arrow, **Untitled deck**, the state **Draft** and **Rules**.
- The chat shows **What is this deck for?**.
- The right side shows **Your first slide starts with your story**.
- The message field shows the tokens that are left.
- The arrow goes to the start page. The new deck is in the list.

## If it fails

- A red message shows: the API possibly does not run. Do the quick check in the [README](./README.md).
