import asyncio
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from datetime import datetime
import logging

from .shell_integration import get_shell_executor
from .environment_detection import get_environment_capabilities
from agents.claude_agent import ClaudeAgent
from agents.base_agent import AgentContext
from schemas.artifacts import AgentInput

logger = logging.getLogger(__name__)

@dataclass
class ConversationState:
    session_id: str
    turns: List[Dict[str, Any]]
    current_task: Optional[str]

class ConversationalInterface:
    def __init__(self):
        self.shell_executor = get_shell_executor()
        self.capabilities = get_environment_capabilities()
        self.claude_agent = ClaudeAgent()
        self.conversation_state = ConversationState(
            session_id=f"session_{int(datetime.now().timestamp())}",
            turns=[],
            current_task=None,
        )
        self.greeting_message = self._generate_greeting()
    
    def _generate_greeting(self) -> str:
        env_type = self.capabilities.environment_type.value
        
        greetings = {
            'replit': "Hey! I see we're working in Replit. I've adapted to the environment and I'm ready to help.",
            'docker': "Hello! Running in a Docker container. I've configured for the environment limitations.",
            'local': "Hi! We're in a local development environment with full capabilities. What would you like to work on?",
            'unknown': "Hello! I'm analyzing the environment... Ready to help however I can."
        }
        
        greeting = greetings.get(env_type, greetings['unknown'])
        
        if not self.capabilities.can_write_files:
            greeting += " Note: File operations are restricted, but I can help with planning and code generation."
        
        return greeting
    
    async def process_message(self, user_message: str) -> str:
        turn = {
            'timestamp': datetime.now().isoformat(),
            'user_message': user_message,
            'turn_number': len(self.conversation_state.turns) + 1
        }
        
        try:
            intent = self._analyze_intent(user_message)
            
            # Handle special system commands directly
            if intent['type'] == 'status_check':
                response = await self._handle_status_check()
            elif intent['type'] == 'claude_agent_request':
                response = await self._handle_claude_agent_request(user_message, intent)
            else:
                # Use Claude agent for all other interactions
                response = await self._process_with_claude(user_message)
            
            turn['assistant_response'] = response
            turn['intent'] = intent
            
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            response = f"I ran into an issue: {str(e)}. Could you try rephrasing that?"
            turn['assistant_response'] = response
            turn['error'] = str(e)
        
        self.conversation_state.turns.append(turn)
        if len(self.conversation_state.turns) > 20:
            self.conversation_state.turns = self.conversation_state.turns[-16:]
        
        return response
    
    async def _process_with_claude(self, user_message: str) -> str:
        """Process message using Claude agent"""
        
        # Create agent input
        agent_input = AgentInput(
            task_description=user_message,
            correlation_id=self.conversation_state.session_id
        )
        
        # Create agent context
        context = AgentContext(
            session_id=self.conversation_state.session_id,
            request_id=f"req_{int(datetime.now().timestamp())}",
            user_preferences={},
            environment_capabilities=self.capabilities.to_dict(),
            previous_outputs=[],
            current_workspace=str(self.shell_executor.effective_workspace)
        )
        
        # Process with Claude agent
        result = await self.claude_agent.execute_with_context(agent_input, context)
        
        if result.success:
            return result.content
        else:
            return f"I encountered an error: {result.error_message}"
    
    def _analyze_intent(self, message: str) -> Dict[str, Any]:
        message_lower = message.lower().strip()
        
        # Only handle basic system commands locally
        if any(greeting in message_lower for greeting in ['hello', 'hi', 'hey']):
            return {'type': 'greeting'}
        
        if message_lower in ['status', 'info'] and len(message_lower.split()) == 1:
            return {'type': 'status_check'}
        
        # Route ALL other requests through ExecutiveBoardroom
        return {'type': 'claude_agent_request'}
    
    async def _handle_greeting(self) -> str:
        if len(self.conversation_state.turns) == 0:
            return self.greeting_message + "\n\nWhat would you like to work on?"
        else:
            return "Hey again! What's next?"
    
    async def _handle_claude_agent_request(self, message: str, intent: Dict[str, Any]) -> str:
        """Route complex requests through ExecutiveBoardroom"""
        try:
            from core.boardroom import get_executive_boardroom
            
            boardroom = get_executive_boardroom()
            
            # Create context for boardroom
            context = {
                'session_id': self.conversation_state.session_id,
                'request_id': f"req_{int(datetime.now().timestamp())}",
                'user_preferences': {},
                'environment_capabilities': self.capabilities.to_dict(),
                'workspace': str(self.shell_executor.effective_workspace)
            }
            
            # Let boardroom analyze collaboratively and route the request
            decision = await boardroom.analyze_request_collaboratively(message, context)
            response = await boardroom.coordinate_response(message, decision, context)
            
            # Add collaborative decision info
            executive_summary = f"\n\n[🏛️ Executive Boardroom Decision]\n"
            executive_summary += f"Lead: {decision.lead_llm.value.upper()} (confidence: {decision.confidence:.1f})\n"
            executive_summary += f"Support: {', '.join([llm.value.upper() for llm in decision.supporting_llms])}\n"
            if decision.discussion_summary:
                executive_summary += f"Discussion: {decision.discussion_summary[:150]}...\n"
            if decision.collaborative_insights:
                executive_summary += f"Collaborative Insights: {', '.join(decision.collaborative_insights[:3])}"
            
            response += executive_summary
            
            return response
                
        except Exception as e:
            return f"Error in executive routing: {str(e)}"

    async def _handle_status_check(self) -> str:
        caps = self.capabilities
        
        status = f"*Environment:* {caps.environment_type.value}\n"
        status += f"*Workspace:* {self.shell_executor.effective_workspace}\n\n"
        status += "**Capabilities:**\n"
        status += f"- File operations: {'✓' if caps.can_write_files else '✗'}\n"
        status += f"- Command execution: {'✓' if caps.can_execute_commands else '✗'}\n"
        status += f"- Package installation: {'✓' if caps.can_install_packages else '✗'}\n"
        
        if caps.restrictions:
            status += f"\n**Restrictions:** {', '.join(caps.restrictions)}"
        
        return status
    
    async def _handle_file_operation(self, message: str, intent: Dict[str, Any]) -> str:
        if not self.capabilities.can_write_files:
            return "I can't write files in this environment, but I can generate the code for you to save manually."
        
        return "I can help with file operations. What file would you like me to create or modify?"
    
    async def _handle_command_execution(self, message: str, intent: Dict[str, Any]) -> str:
        if not self.capabilities.can_execute_commands:
            return "Command execution is restricted in this environment. I can suggest commands for you to run."
        
        return "I can run commands for you. What would you like me to execute?"

async def chat_mode():
    """Interactive chat mode"""
    interface = ConversationalInterface()
    
    print(interface.greeting_message)
    print("\nType 'exit' to quit.\n")
    
    while True:
        try:
            user_input = input("You: ").strip()
            
            if user_input.lower() in ['exit', 'quit']:
                print("CodeCompanion: Goodbye!")
                break
            
            if not user_input:
                continue
            
            response = await interface.process_message(user_input)
            print(f"\nCodeCompanion: {response}\n")
            
        except KeyboardInterrupt:
            print("\n\nCodeCompanion: Goodbye!")
            break
        except Exception as e:
            print(f"\nCodeCompanion: Error: {e}\n")

def get_conversational_interface() -> ConversationalInterface:
    return ConversationalInterface()