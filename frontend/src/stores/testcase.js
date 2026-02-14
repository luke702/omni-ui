import { defineStore } from 'pinia'
import {
  getTestCases,
  getTestCase,
  createTestCase,
  updateTestCase,
  deleteTestCase,
  executeTestCase,
} from '@/api/testcases'

export const useTestCaseStore = defineStore('testcase', {
  state: () => ({
    list: [],
    current: null,
  }),
  actions: {
    async fetchList(params) {
      const res = await getTestCases(params)
      this.list = res.data?.data ?? res.data ?? []
      return this.list
    },
    async fetchOne(id) {
      const res = await getTestCase(id)
      this.current = res.data?.data ?? res.data
      return this.current
    },
    async create(data) {
      const res = await createTestCase(data)
      return res.data?.data ?? res.data
    },
    async update(id, data) {
      const res = await updateTestCase(id, data)
      return res.data?.data ?? res.data
    },
    async remove(id) {
      await deleteTestCase(id)
    },
    async execute(id) {
      const res = await executeTestCase(id)
      return res.data?.data ?? res.data
    },
  },
})
