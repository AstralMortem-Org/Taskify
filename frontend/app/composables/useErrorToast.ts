// Runs an action; a failure becomes a toast. Resolves to whether it succeeded.
export function useErrorToast() {
  const toast = useToast()

  return async (action: () => Promise<unknown>): Promise<boolean> => {
    try {
      await action()
      return true
    } catch (err) {
      toast.add({ title: apiErrorMessage(err), color: 'error' })
      return false
    }
  }
}
