// Closes a form when its scrim is clicked. A drag that selects text in a field and ends
// on the scrim also fires a click there, so the press has to start on the scrim too.
export function useScrimClose(close: () => void): {
  onScrimMouseDown: (event: MouseEvent) => void;
  onScrimClick: (event: MouseEvent) => void;
} {
  let pressStartedInForm = false;
  return {
    onScrimMouseDown(event) {
      pressStartedInForm = event.target !== event.currentTarget;
    },
    onScrimClick(event) {
      if (event.target === event.currentTarget && !pressStartedInForm) close();
      pressStartedInForm = false;
    },
  };
}
