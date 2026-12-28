[← Scenarios](./README.md)

# Scenario 2: go from an idea to an approved plan

Goal: the assistant makes a plan, you change it, and you approve it.

Start on the deck of [scenario 1](./01-create-a-deck.md). If you want rules for every slide, do [scenario 9](./09-rules-and-knowledge.md) now, before the slides are written.

## Steps

1. Write this message in the message field. Press **Enter**. **Shift + Enter** makes a new line.

   ```text
   Làm giúp tôi một bộ slide 3 trang về consistent hashing, bằng tiếng Việt, cho kỹ sư phần mềm đã biết hệ phân tán cơ bản.
   ```

   ![The first message before you send it](./images/02-message.png)

2. If the assistant has a question, the right side shows it with choices. Select a choice, or select **Other** and type your answer. Then select **Send answer**. A clear first message gives fewer questions.

3. Wait until the state is **Plan to review**. Read **Review the plan**. It shows what the assistant knows, then each slide with its title and its points.

   ![The plan to review](./images/02-plan-review.png)

4. To change the plan, select **Request changes**. Write the change in **What should change?**. Select **Send changes**. Then read the new plan.

   ![A request to change the plan](./images/02-plan-changes.png)

5. Select **Approve plan**. The chat shows **The plan is approved. Build the deck.** The build starts.

6. Continue with [scenario 3](./03-build.md).

## Check

- While the assistant works, the state is **The assistant is working**. The chat shows the tools that it uses.
- The plan says how many slides it has.
- The deck name is now the title of the first slide.
- After the approval, you cannot approve again. To change the slides, ask in the chat.

## If it fails

- A red message shows in the chat: send your message again.
- Nothing happens for some minutes: read the terminal of the API. Check the token or the Azure values in `.env`.

## Known limits

Some labels in the plan are in English, for example **Audience** and **Slide count**.
