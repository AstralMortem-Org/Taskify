export default defineNuxtRouteMiddleware((to) => {
  if (!useAuth().loggedIn.value) {
    return navigateTo({ path: '/auth/login', query: { redirect: to.fullPath } })
  }
})
