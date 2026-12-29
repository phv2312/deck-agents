import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";
import { useSyncExternalStore } from "react";

import { isSessionExpired, subscribeSession } from "@/shared/api";
import { SHARED_TEXTS } from "@/shared/texts";

/** A full page load of this address starts the login. Without it, the page loads again. */
function signIn(): void {
  const url = import.meta.env.VITE_LOGIN_URL;
  if (url) window.location.assign(url);
  else window.location.reload();
}

export function SessionExpiredDialog(): React.JSX.Element {
  const open = useSyncExternalStore(subscribeSession, isSessionExpired);
  return (
    <Dialog open={open}>
      <DialogTitle>{SHARED_TEXTS.session.title}</DialogTitle>
      <DialogContent>
        <DialogContentText>{SHARED_TEXTS.session.body}</DialogContentText>
      </DialogContent>
      <DialogActions>
        <Button variant="contained" onClick={signIn}>
          {SHARED_TEXTS.session.signIn}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
