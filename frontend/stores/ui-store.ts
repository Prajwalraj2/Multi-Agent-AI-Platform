/**
 * UI State Store
 * 
 * Zustand store for managing UI state including sidebar,
 * modals, and other global UI concerns.
 */

import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";

interface UIState {
  sidebarCollapsed: boolean;
  sidebarMobileOpen: boolean;
  commandMenuOpen: boolean;
}

interface UIActions {
  toggleSidebar: () => void;
  setSidebarCollapsed: (collapsed: boolean) => void;
  toggleMobileSidebar: () => void;
  setMobileSidebarOpen: (open: boolean) => void;
  toggleCommandMenu: () => void;
  setCommandMenuOpen: (open: boolean) => void;
}

type UIStore = UIState & UIActions;

const initialState: UIState = {
  sidebarCollapsed: false,
  sidebarMobileOpen: false,
  commandMenuOpen: false,
};

export const useUIStore = create<UIStore>()(
  persist(
    (set) => ({
      ...initialState,

      toggleSidebar: () => {
        set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed }));
      },

      setSidebarCollapsed: (collapsed: boolean) => {
        set({ sidebarCollapsed: collapsed });
      },

      toggleMobileSidebar: () => {
        set((state) => ({ sidebarMobileOpen: !state.sidebarMobileOpen }));
      },

      setMobileSidebarOpen: (open: boolean) => {
        set({ sidebarMobileOpen: open });
      },

      toggleCommandMenu: () => {
        set((state) => ({ commandMenuOpen: !state.commandMenuOpen }));
      },

      setCommandMenuOpen: (open: boolean) => {
        set({ commandMenuOpen: open });
      },
    }),
    {
      name: "macp-ui",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        sidebarCollapsed: state.sidebarCollapsed,
      }),
    }
  )
);

/** Hook for sidebar collapsed state */
export function useSidebarCollapsed() {
  return useUIStore((state) => state.sidebarCollapsed);
}

/** Hook for sidebar mobile open state */
export function useSidebarMobileOpen() {
  return useUIStore((state) => state.sidebarMobileOpen);
}

/** Hook for toggle sidebar */
export function useToggleSidebar() {
  return useUIStore((state) => state.toggleSidebar);
}

/** Hook for set sidebar collapsed */
export function useSetSidebarCollapsed() {
  return useUIStore((state) => state.setSidebarCollapsed);
}

/** Hook for toggle mobile sidebar */
export function useToggleMobileSidebar() {
  return useUIStore((state) => state.toggleMobileSidebar);
}

/** Hook for set mobile sidebar open */
export function useSetMobileSidebarOpen() {
  return useUIStore((state) => state.setMobileSidebarOpen);
}

/** Hook for sidebar actions - stable reference */
export function useSidebarActions() {
  const toggle = useUIStore((state) => state.toggleSidebar);
  const setCollapsed = useUIStore((state) => state.setSidebarCollapsed);
  const toggleMobile = useUIStore((state) => state.toggleMobileSidebar);
  const setMobileOpen = useUIStore((state) => state.setMobileSidebarOpen);
  return { toggle, setCollapsed, toggleMobile, setMobileOpen };
}

/** Combined sidebar hook - use individual hooks for better performance */
export function useSidebar() {
  const collapsed = useSidebarCollapsed();
  const mobileOpen = useSidebarMobileOpen();
  const actions = useSidebarActions();
  return { collapsed, mobileOpen, ...actions };
}

/** Hook for command menu open state */
export function useCommandMenuOpen() {
  return useUIStore((state) => state.commandMenuOpen);
}

/** Hook for command menu actions */
export function useCommandMenuActions() {
  const toggle = useUIStore((state) => state.toggleCommandMenu);
  const setOpen = useUIStore((state) => state.setCommandMenuOpen);
  return { toggle, setOpen };
}

/** Combined command menu hook */
export function useCommandMenu() {
  const open = useCommandMenuOpen();
  const actions = useCommandMenuActions();
  return { open, ...actions };
}
