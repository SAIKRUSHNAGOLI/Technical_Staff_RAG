import { ReactNode, createElement } from 'react';

interface ButtonProps {
    children: ReactNode;
    onClick?: () => void;
    variant?: 'primary' | 'outline' | 'ghost';
    icon?: ReactNode;
    as?: 'button' | 'span';
    type?: 'button' | 'submit';
    disabled?: boolean;
    className?: string;
}

export function Button({
    children,
    onClick,
    variant = 'primary',
    icon,
    as = 'button',
    type = 'button',
    disabled = false,
    className = ''
}: ButtonProps) {
    const baseClasses = 'inline-flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-colors cursor-pointer';

    const variantClasses = {
        primary: 'bg-blue-600 text-white hover:bg-blue-700 disabled:bg-blue-300',
        outline: 'border border-gray-300 text-gray-700 hover:bg-gray-50 disabled:opacity-50',
        ghost: 'text-gray-700 hover:bg-gray-100 disabled:opacity-50'
    };

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (disabled) return;
        if (e.key === 'Enter' || e.key === ' ') {
            if (e.key === ' ') {
                e.preventDefault();
            }
            onClick?.();
        }
    };
    
    const disabledClasses = disabled ? 'opacity-50 cursor-not-allowed' : '';

    if (as === 'span') {
        return createElement(as, {
            onClick: disabled ? undefined : onClick,
            onKeyDown: handleKeyDown,
            role: "button",
            tabIndex: disabled ? -1 : 0,
            'aria-disabled': disabled,
            className: `${baseClasses} ${variantClasses[variant]} ${disabledClasses} ${className}`
        }, icon, children);
    }

    return createElement(as, {
        onClick,
        type,
        disabled,
        className: `${baseClasses} ${variantClasses[variant]} ${disabledClasses} ${className}`
    }, icon, children);}
