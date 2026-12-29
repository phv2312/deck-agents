from dataclasses import dataclass


@dataclass(frozen=True)
class Cap[T: (int, float)]:
    value: T
    reason: str


# One chat turn and its history
TURN_MODEL_CALLS = Cap(20, "a turn that needs more model calls is going in circles")
TURN_SHUTDOWN_SECONDS = Cap(10, "time for a cancelled turn to store its usage and history")
HISTORY_ITEMS = Cap(20, "older chat items cost tokens in every call and rarely matter")
OLD_TOOL_OUTPUT_CHARS = Cap(1_000, "a tool output of an earlier turn is only context")

# One answer of a model
SINGLE_ANSWER_TURNS = Cap(1, "a writer, reviewer, element or picture call is one answer")
SCHEMA_ANSWER_TURNS = Cap(4, "Claude fills a schema with a tool call, and may correct it")
ELEMENT_ATTEMPTS = Cap(2, "the first try and one retry; the user waits for this edit")
ERROR_DETAIL_CHARS = Cap(120, "enough of an error to know it, without a model reply in it")
DESCRIBE_SECONDS = Cap(20.0, "an upload must not wait longer for its description")

# Claude through Pydantic AI
CLAUDE_TOOL_OUTPUT_CHARS = Cap(45_000, "Claude Code loses a tool output of 50,000 characters")
CLAUDE_OUTPUT_TOKENS = Cap(32_000, "a slide or a turn must not be cut off; the default is 16,384")

# Pictures for the reviewer
REVIEW_PICTURE_WIDTH = Cap(960, "a slide of 1280 px stays readable, and the picture costs less")

# Writers
WRITER_ATTEMPTS = Cap(3, "content errors that remain after three tries rarely go away")
WRITER_CONCURRENCY = Cap(4, "more slides at once hit the rate limit of the model service")
WRITER_TURNS = Cap(12, "read the brief, save the slide, and correct it twice")
WRITER_MODEL_TRIES = Cap(5, "a model service that fails five times in a row is down")
WRITER_SECONDS = Cap(1800.0, "a writer waits for the writers before it")
FOREGROUND_SECONDS = Cap(0.5, "the user can talk while the writers work")


MOTION_STEPS = Cap(5, "a longer process is two slides")

# Research of a topic
RESEARCH_TURNS = Cap(30, "a few searches and about ten pages")
RESEARCH_SECONDS = Cap(600.0, "the user waits for the research in the chat")
RESEARCH_WRAP_UP_SECONDS = Cap(60.0, "time to write the result")
RESEARCH_PAGE_CHARS = Cap(40_000, "the method of a paper is far down its page")
RESEARCH_CHARS = Cap(45_000, "the research file goes into the interview")
RESEARCH_RETRIES = Cap(5, "the model may correct a tool call")
RESEARCH_PAGE_BYTES = Cap(5 * 1024 * 1024, "a text page is far smaller")
RESEARCH_PAGE_SECONDS = Cap(30, "a page that loads longer is skipped")
PROGRESS_CHARS = Cap(200, "one line under a tool call in the chat")

# Projects and their content
TOKEN_BUDGET = Cap(512_000, "enough for several decks; the user can raise it")
MAX_TOKEN_BUDGET = Cap(1_000_000_000, "a typing error must not remove the budget")
UPLOAD_BYTES = Cap(10 * 1024 * 1024, "a photo of a phone fits")
UPLOAD_COUNT = Cap(20, "each picture is listed in the prompts")
UPLOAD_PIXELS = Cap(40_000_000, "a decoded picture above this can use up the memory")
UPLOAD_SIDE = Cap(1920, "a slide is 1280 px wide: more pixels only cost space")
ALT_CHARS = Cap(300, "the description of a picture goes into prompts")
NAME_CHARS = Cap(100, "the name of a picture goes into prompts")
DIRECTIVES = Cap(20, "standing directives go to every writer call")
DIRECTIVE_CHARS = Cap(300, "a directive is one rule, not a document")

# Requests of the HTTP API
STREAM_PING_SECONDS = Cap(15.0, "a proxy closes a stream that is silent for long")
PAGE_SIZE = Cap(100, "a list response stays small")
PROJECT_NAME_CHARS = Cap(120, "a name fits in the header")
MESSAGE_CHARS = Cap(8_000, "a chat message or an answer goes into prompts")
INSTRUCTION_CHARS = Cap(20_000, "an instruction for a slide goes into prompts")
SLIDE_HTML_CHARS = Cap(200_000, "a slide is far smaller than this")
ELEMENT_HTML_CHARS = Cap(50_000, "one element of a slide goes into a prompt")

# Login
AUTH_KEY_SECONDS = Cap(5, "a key endpoint that does not answer by then is down")
AUTH_KEYS = Cap(16, "a load balancer signs with few keys at a time")

# Database
DATABASE_CONNECT_SECONDS = Cap(3, "a database that does not answer by then is down")
DATABASE_STATEMENT_SECONDS = Cap(30, "each statement reads or writes a few rows")
DATABASE_COMMAND_SECONDS = Cap(35, "a server that did not stop the statement by then is gone")

# Chrome and storage
CHROME_SECONDS = Cap(40.0, "a page that loads longer is broken")
CHROME_PROCESSES = Cap(2, "each Chrome uses much memory")
STORAGE_KEY_BYTES = Cap(1024, "the key limit of S3, so that a move to it stays possible")
STORAGE_CONNECT_SECONDS = Cap(3, "an S3 server that does not answer by then is down")
STORAGE_READ_SECONDS = Cap(20, "the largest object is one picture of a few megabytes")
STORAGE_ATTEMPTS = Cap(3, "an S3 request can fail once for a short time")
