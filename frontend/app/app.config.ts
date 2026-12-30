export default defineAppConfig({
  ui: {
    colors: {
      primary: 'blue',
      neutral: 'zinc'
    },
    button: {
      slots: { base: 'cursor-pointer' }
    },
    // The app's card: borderless white, body padding only.
    card: {
      slots: {
        root: 'rounded-2xl',
        body: 'p-4 sm:p-4'
      },
      variants: {
        variant: {
          outline: { root: 'ring-0 divide-y-0' }
        }
      }
    }
  }
})
