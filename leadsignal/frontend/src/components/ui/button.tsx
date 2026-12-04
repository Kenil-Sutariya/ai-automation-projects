import type { ComponentProps } from 'react'
import { cva, type VariantProps } from 'class-variance-authority'
import { twMerge } from 'tailwind-merge'

const buttonVariants = cva(
  'inline-flex min-h-10 items-center justify-center gap-2 rounded-lg px-3.5 text-sm font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-violet-600 disabled:pointer-events-none disabled:opacity-50',
  {
    variants: {
      variant: {
        default: 'bg-[#603cd6] text-white hover:bg-[#5130bc] shadow-sm',
        outline: 'border border-[#dddfe8] bg-white text-[#35384a] hover:bg-[#f5f3fc]',
        ghost: 'text-[#535769] hover:bg-[#eeebf9]',
      },
    },
    defaultVariants: { variant: 'default' },
  },
)

type ButtonProps = ComponentProps<'button'> & VariantProps<typeof buttonVariants>

export function Button({ variant, className, ...props }: ButtonProps) {
  return <button className={twMerge(buttonVariants({ variant }), className)} {...props} />
}
