import { defineStore } from 'pinia'
import {
  getProjects,
  getProject,
  createProject,
  updateProject,
  deleteProject,
} from '@/api/projects'

export const useProjectStore = defineStore('project', {
  state: () => ({
    list: [],
    current: null,
  }),
  actions: {
    async fetchList() {
      const res = await getProjects()
      this.list = res.data?.data ?? res.data ?? []
      return this.list
    },
    async fetchOne(id) {
      const res = await getProject(id)
      this.current = res.data?.data ?? res.data
      return this.current
    },
    async create(data) {
      const res = await createProject(data)
      return res.data?.data ?? res.data
    },
    async update(id, data) {
      const res = await updateProject(id, data)
      return res.data?.data ?? res.data
    },
    async remove(id) {
      await deleteProject(id)
    },
  },
})
