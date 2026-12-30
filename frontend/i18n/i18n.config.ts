export default defineI18nConfig(() => {
  // one, few and many: 1 картка, 2 картки, 5 карток
  const ukrainian = new Intl.PluralRules('uk')

  return {
    pluralRules: {
      uk: (count: number) => ['one', 'few', 'many'].indexOf(ukrainian.select(count))
    }
  }
})
