import { Button as ButtonPrimitive } from '@base-ui/react/button'
import { cva, type VariantProps } from 'class-variance-authority'

const buttonVariants = cva('ui-button', {
  variants: {
    variant: { default: 'ui-primary', outline: 'ui-outline', ghost: 'ui-ghost', accent: 'ui-accent' },
    size: { default: '', icon: 'ui-icon', large: 'ui-large' },
  },
  defaultVariants: { variant: 'default', size: 'default' },
})

type ButtonProps = Omit<ButtonPrimitive.Props, 'className'> & VariantProps<typeof buttonVariants> & {
  className?: string
}

export function Button({ className, variant, size, ...props }: ButtonProps) {
  return <ButtonPrimitive data-slot="button" className={buttonVariants({ variant, size, className })} {...props} />
}
