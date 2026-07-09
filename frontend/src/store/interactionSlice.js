import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import { fetchLatestInteraction, saveInteraction } from '../api'
import { sendMessage } from './chatSlice'

export const loadLatest = createAsyncThunk('interaction/loadLatest', () =>
  fetchLatestInteraction()
)

export const saveForm = createAsyncThunk('interaction/saveForm', (_, { getState }) =>
  saveInteraction(getState().interaction.current)
)

export const emptyInteraction = {
  id: null,
  hcp_name: '',
  interaction_type: 'Meeting',
  date: '',
  time: '',
  attendees: '',
  topics_discussed: '',
  materials_shared: '',
  samples_distributed: '',
  sentiment: 'Neutral',
  outcomes: '',
  follow_up_actions: '',
  ai_suggested_followups: '',
}

const applyInteraction = (state, incoming) => {
  const next = { ...emptyInteraction, ...incoming }
  state.lastUpdatedFields = Object.keys(next).filter(
    (key) =>
      key !== 'id' &&
      String(state.current[key] ?? '') !== String(next[key] ?? '')
  )
  state.current = next
}

const interactionSlice = createSlice({
  name: 'interaction',
  initialState: {
    current: { ...emptyInteraction },
    lastUpdatedFields: [],
    saving: false,
  },
  reducers: {
    updateField(state, action) {
      const { field, value } = action.payload
      state.current[field] = value
    },
    clearForm(state) {
      state.current = { ...emptyInteraction }
      state.lastUpdatedFields = []
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.fulfilled, (state, action) => {
        if (action.payload.interaction) {
          applyInteraction(state, action.payload.interaction)
        }
      })
      .addCase(loadLatest.fulfilled, (state, action) => {
        if (action.payload) {
          state.current = { ...emptyInteraction, ...action.payload }
        }
      })
      .addCase(saveForm.pending, (state) => {
        state.saving = true
      })
      .addCase(saveForm.fulfilled, (state, action) => {
        state.saving = false
        state.current = { ...emptyInteraction, ...action.payload }
      })
      .addCase(saveForm.rejected, (state) => {
        state.saving = false
      })
  },
})

export const { updateField, clearForm } = interactionSlice.actions
export default interactionSlice.reducer
