import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import { AppRouter } from "./router/AppRouter.tsx";
import { Toaster } from "sonner";

// Vite React App のエントリーポイント。
// id="root" のDOMに対してReactをマウントする。
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <AppRouter />
    <Toaster position="top-right" richColors closeButton />
  </StrictMode>
);
