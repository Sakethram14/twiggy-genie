/** A router small enough to read: the address bar is the state, and the browser's own history does the rest. */
import { useSyncExternalStore, type ComponentProps, type MouseEvent } from "react";

const subscribe = (changed: () => void) => {
  addEventListener("popstate", changed);
  return () => removeEventListener("popstate", changed);
};

export function navigate(to: string) {
  if (to !== location.pathname + location.search) history.pushState(null, "", to);
  dispatchEvent(new PopStateEvent("popstate"));
}

export const usePath = () => useSyncExternalStore(subscribe, () => location.pathname);

export function Link({ to, onClick, ...rest }: { to: string } & ComponentProps<"a">) {
  const go = (event: MouseEvent<HTMLAnchorElement>) => {
    onClick?.(event);
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.button) return; // let "open in new tab" work
    event.preventDefault();
    navigate(to);
  };
  return <a href={to} onClick={go} {...rest} />;
}
