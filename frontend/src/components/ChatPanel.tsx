import { useState, useEffect, useRef } from 'react'
import { Send, Loader2, Sparkles } from 'lucide-react'
import { useChatMessages, useSendMessage } from '@/hooks/useChat'
import ReactMarkdown from 'react-markdown'

interface ChatPanelProps {
  reportId: string
  sessionId: string | null
}

function ChatPanel({ reportId, sessionId }: ChatPanelProps) {
  const [message, setMessage] = useState('')
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const { data: messages } = useChatMessages(sessionId || '')
  const sendMessage = useSendMessage()

  // Auto scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = () => {
    if (!message.trim() || !sessionId) return

    sendMessage.mutate(
      { sessionId, content: message.trim() },
      {
        onSuccess: () => {
          setMessage('')
        },
      }
    )
  }

  const handleQuickQuestion = (question: string) => {
    if (!sessionId) return
    sendMessage.mutate({ sessionId, content: question })
  }

  const quickQuestions = [
    '总结这份报告的核心观点',
    '报告的主要风险有哪些?',
    '报告的投资建议是什么?',
    '报告提到的目标价是多少?',
  ]

  return (
    <div className="h-full flex flex-col bg-white border-l border-gray-200">
      {/* Header */}
      <div className="px-4 py-3 border-b border-gray-200">
        <div className="flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-primary-600" />
          <h3 className="font-semibold text-gray-900">AI 助手</h3>
        </div>
        <p className="text-xs text-gray-500 mt-1">
          基于研报内容的智能问答
        </p>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {!sessionId ? (
          <div className="h-full flex items-center justify-center">
            <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
          </div>
        ) : !messages || messages.length === 0 ? (
          <>
            {/* 空白状态 - 显示快速提问 */}
            {!sendMessage.isPending ? (
              <div className="h-full flex flex-col items-center justify-center text-center px-4">
                <Sparkles className="w-12 h-12 text-gray-300 mb-4" />
                <p className="text-gray-600 mb-4">
                  开始与 AI 对话,了解研报内容
                </p>
                <div className="space-y-2 w-full">
                  <p className="text-xs text-gray-500 mb-2">快速提问:</p>
                  {quickQuestions.map((q, i) => (
                    <button
                      key={i}
                      onClick={() => handleQuickQuestion(q)}
                      disabled={!sessionId || sendMessage.isPending}
                      className="block w-full text-left px-3 py-2 text-sm bg-gray-50 hover:bg-gray-100 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              /* 第一次提问的思考状态 */
              <div className="h-full flex items-center justify-center">
                <div className="bg-gradient-to-r from-primary-50 to-blue-50 rounded-2xl px-8 py-6 shadow-sm">
                  <div className="flex flex-col items-center gap-3">
                    <Loader2 className="w-12 h-12 animate-spin text-primary-600" />
                    <div className="text-center">
                      <p className="text-base font-medium text-gray-900 animate-pulse">AI正在思考中...</p>
                      <p className="text-xs text-gray-500 mt-1">正在分析研报内容</p>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </>
        ) : (
          <>
            {/* 有消息历史 */}
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex ${
                  msg.role === 'user' ? 'justify-end' : 'justify-start'
                }`}
              >
                <div
                  className={`max-w-[85%] rounded-lg px-4 py-2 ${
                    msg.role === 'user'
                      ? 'bg-primary-600 text-white'
                      : 'bg-gray-100 text-gray-900'
                  }`}
                >
                  {msg.role === 'assistant' ? (
                    <ReactMarkdown className="prose prose-sm max-w-none">
                      {msg.content}
                    </ReactMarkdown>
                  ) : (
                    <p className="text-sm">{msg.content}</p>
                  )}
                </div>
              </div>
            ))}
            
            {/* 思考状态 - 在消息列表中 */}
            {sendMessage.isPending && (
              <div className="flex justify-start">
                <div className="bg-gradient-to-r from-gray-50 to-gray-100 rounded-lg px-4 py-3 shadow-sm">
                  <div className="flex items-center gap-3">
                    <Loader2 className="w-5 h-5 animate-spin text-primary-600" />
                    <div>
                      <p className="text-sm font-medium text-gray-900 animate-pulse">AI正在思考中...</p>
                      <p className="text-xs text-gray-500 mt-0.5">正在生成回复</p>
                    </div>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      {/* Input */}
      <div className="p-4 border-t border-gray-200 bg-gray-50">
        {sendMessage.isPending && (
          <div className="mb-2 flex items-center gap-2 text-xs text-primary-600">
            <Loader2 className="w-3 h-3 animate-spin" />
            <span>AI正在回复中，请稍候...</span>
          </div>
        )}
        <div className="flex gap-2">
          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && !sendMessage.isPending && handleSend()}
            placeholder={sendMessage.isPending ? "AI正在思考中..." : "输入问题..."}
            disabled={!sessionId || sendMessage.isPending}
            className="flex-1 input text-sm disabled:opacity-50 disabled:bg-gray-100"
          />
          <button
            onClick={handleSend}
            disabled={!message.trim() || !sessionId || sendMessage.isPending}
            className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed min-w-[40px] flex items-center justify-center"
          >
            {sendMessage.isPending ? (
              <Loader2 size={16} className="animate-spin" />
            ) : (
              <Send size={16} />
            )}
          </button>
        </div>
      </div>
    </div>
  )
}

export default ChatPanel
