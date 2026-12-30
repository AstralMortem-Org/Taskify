// Load the current user before the first route resolves, so middleware sees it.
export default defineNuxtPlugin(async () => {
  await useAuth().fetchUser()
})
