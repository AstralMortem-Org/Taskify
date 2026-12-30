export default defineAppConfig({
  ui: {
    colors: {
      primary: 'blue',
      // Marks what works by itself: rules and AI assistants. Epics wear it too.
      secondary: 'violet',
      neutral: 'slate'
    },
    button: {
      slots: { base: 'cursor-pointer' }
    },
    // Corners get smaller inwards: a card is xl, what lies in it lg.
    card: {
      slots: {
        root: 'rounded-xl',
        body: 'p-4 sm:p-5'
      }
    },
    header: {
      slots: {
        root: 'h-14 bg-default',
        container: 'max-w-none px-3 sm:px-4 lg:px-6',
        center: 'hidden'
      }
    },
    pageHeader: {
      slots: {
        root: 'mb-4 border-0 py-0',
        wrapper: 'flex-row flex-wrap items-center justify-between gap-x-4 gap-y-2',
        title: 'min-w-0 text-2xl font-semibold tracking-tight wrap-anywhere text-inherit sm:text-2xl'
      }
    }
  }
})
