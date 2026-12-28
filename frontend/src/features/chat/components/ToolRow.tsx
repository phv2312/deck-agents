import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

import { ToolStatusMark } from "@/features/chat/components/ToolStatusMark";
import { CHAT_TEXTS } from "@/features/chat/texts";
import type { ToolCall } from "@/features/chat/types";

interface ToolRowProps {
  call: ToolCall;
}

/** One tool call: its name, its status, and what it does now. */
export function ToolRow({ call }: ToolRowProps): React.JSX.Element {
  const progress = call.status === "running" ? call.progress : undefined;
  const line = progress ? CHAT_TEXTS.tools.progress[progress.action](progress.detail) : null;
  return (
    <Box
      component="li"
      sx={{ display: "flex", alignItems: "center", gap: 1, px: 1.5, py: 0.5, minHeight: 36, borderBottom: 1, borderColor: "divider", "&:last-child": { borderBottom: 0 } }}
    >
      <div className="flex min-w-0 flex-1 flex-col">
        <Typography variant="caption" noWrap sx={{ fontFamily: "ui-monospace, Menlo, monospace", fontWeight: 700 }}>
          {call.name}
        </Typography>
        {line ? (
          <Typography variant="caption" noWrap color="text.secondary" title={line}>
            {line}
          </Typography>
        ) : null}
      </div>
      <ToolStatusMark status={call.status} />
    </Box>
  );
}
