import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import { sendChat } from '../api'

export const sendMessage = createAsyncThunk(
  'chat/sendMessage',
  async (text, { getState }) => {
    const state = getState()
    const history = state.chat.messages
      .slice(-8)
      .map((m) => ({ role: m.role, text: m.text }))
    return sendChat({
      message: text,
      interaction_id: state.interaction.current.id || null,
      history,
      form_data: state.interaction.current,
    })
  }
)

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    messages: [],
    sending: false,
    error: null,
  },
  reducers: {
    addUserMessage(state, action) {
      state.messages.push({ role: 'user', text: action.payload })
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state) => {
        state.sending = true
        state.error = null
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.sending = false
        state.messages.push({
          role: 'assistant',
          text: action.payload.reply,
          tools: action.payload.tools_used || [],
        })
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.sending = false
        state.error = action.error.message
        state.messages.push({
          role: 'assistant',
          text: `Something went wrong: ${action.error.message}`,
          tools: [],
          isError: true,
        })
      })
  },
})

export const { addUserMessage } = chatSlice.actions
export default chatSlice.reducer
