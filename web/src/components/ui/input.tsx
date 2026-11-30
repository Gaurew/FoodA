import { Input as InputPrimitive } from '@base-ui/react/input'

export function Input({ className = '', ...props }: InputPrimitive.Props & { className?: string }) {
  return <InputPrimitive data-slot="input" className={'ui-input ' + className} {...props} />
}
