import { useSyncExternalStore } from 'react'
import { currentTheme, subscribeTheme, toggleTheme } from '../theme'

export function ThemeToggle() {
    const light = useSyncExternalStore(subscribeTheme, currentTheme) === 'light'
    return (
        <button
            onClick={() => { toggleTheme() }}
            aria-pressed={light}
            title={light ? '어두운 화면으로' : '밝은 화면으로'}
            aria-label={light ? '어두운 화면으로' : '밝은 화면으로'}
            className="border border-outline-variant hover:bg-surface-container-high px-2.5 py-1.5 flex items-center transition-colors"
        >
            <span className="material-symbols-outlined text-[20px] text-on-surface-variant">{light ? 'dark_mode' : 'light_mode'}</span>
        </button>
    )
}
