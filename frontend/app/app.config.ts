export default defineAppConfig({
  ui: {
    colors: {
      primary: 'blue',
      neutral: 'zinc'
    },
    button: {
      slots: { base: 'cursor-pointer' }
    },
    // The app's card: borderless white, body padding only. Corners get smaller inwards:
    // a card is 2xl, a column in it xl, a task in that lg.
    card: {
      slots: {
        root: 'rounded-2xl',
        body: 'p-4 sm:p-5'
      },
      variants: {
        variant: {
          outline: { root: 'ring-0 divide-y-0' }
        }
      }
    },
    header: {
      slots: {
        root: 'border-0 bg-transparent bg-linear-to-r from-primary-200 via-primary-500 to-primary-800 backdrop-blur-none dark:from-primary-950 dark:via-primary-800 dark:to-primary-950',
        container: 'max-w-none px-3 sm:px-4 lg:px-4',
        left: 'flex-1',
        center: 'flex',
        right: 'flex-1'
      }
    },
    pageHeader: {
      slots: {
        root: 'mb-5 pt-0 pb-4',
        wrapper: 'flex-row flex-wrap items-center justify-between gap-x-4 gap-y-2',
        title: 'min-w-0 text-2xl wrap-anywhere text-inherit sm:text-2xl'
      }
    }
  }
})
