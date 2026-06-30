import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { chatApi } from '@/services/api'

export const useChatSession = (reportId: string) => {
  return useMutation({
    mutationFn: () => chatApi.createSession(reportId),
  })
}

export const useChatMessages = (sessionId: string) => {
  return useQuery({
    queryKey: ['chat-messages', sessionId],
    queryFn: () => chatApi.getMessages(sessionId),
    enabled: !!sessionId,
    refetchInterval: 5000, // Refetch every 5 seconds
  })
}

export const useSendMessage = () => {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: ({ sessionId, content }: { sessionId: string; content: string }) =>
      chatApi.sendMessage(sessionId, content),
    onSuccess: (_, { sessionId }) => {
      queryClient.invalidateQueries({ queryKey: ['chat-messages', sessionId] })
    },
  })
}
