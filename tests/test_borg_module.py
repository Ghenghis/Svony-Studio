"""
Tests for Borg Swarm Module
"""
import pytest
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestSwarmCore:
    """Tests for SwarmCore"""
    
    def test_import(self):
        """Test SwarmCore can be imported"""
        from src.borg.swarm_core import SwarmCore, get_swarm_core
        assert SwarmCore is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.borg.swarm_core import get_swarm_core
        sc1 = get_swarm_core()
        sc2 = get_swarm_core()
        assert sc1 is sc2
        
    def test_swarm_config(self):
        """Test SwarmConfig"""
        from src.borg.swarm_core import SwarmConfig
        config = SwarmConfig(name="Test Swarm")
        assert config.name == "Test Swarm"
        assert config.swarm_id  # Auto-generated
        
    def test_swarm_state(self):
        """Test SwarmState enum"""
        from src.borg.swarm_core import SwarmState
        assert SwarmState.OFFLINE is not None
        assert SwarmState.ONLINE is not None
        assert SwarmState.EXECUTING is not None
        
    def test_start_stop(self):
        """Test swarm start/stop"""
        from src.borg.swarm_core import SwarmCore
        swarm = SwarmCore()
        assert swarm.start()
        assert swarm.state.value == "online"
        swarm.stop()
        assert swarm.state.value == "offline"


class TestBorgAgent:
    """Tests for BorgAgent"""
    
    def test_import(self):
        """Test BorgAgent can be imported"""
        from src.borg.agent import BorgAgent, create_agent
        assert BorgAgent is not None
        assert create_agent is not None
        
    def test_agent_config(self):
        """Test AgentConfig"""
        from src.borg.agent import AgentConfig, AgentCapability
        config = AgentConfig(name="Test Agent")
        assert config.name == "Test Agent"
        assert config.agent_id  # Auto-generated
        
    def test_agent_capabilities(self):
        """Test AgentCapability flags"""
        from src.borg.agent import AgentCapability
        caps = AgentCapability.ATTACK | AgentCapability.DEFEND
        assert AgentCapability.ATTACK in caps
        assert AgentCapability.DEFEND in caps
        assert AgentCapability.FARM not in caps
        
    def test_basic_capabilities(self):
        """Test basic capabilities helper"""
        from src.borg.agent import AgentCapability
        basic = AgentCapability.basic_capabilities()
        assert AgentCapability.FARM in basic
        assert AgentCapability.BUILD in basic
        
    def test_create_agent(self):
        """Test agent creation"""
        from src.borg.agent import create_agent, AgentState
        agent = create_agent(name="TestBot")
        assert agent.config.name == "TestBot"
        assert agent.state == AgentState.OFFLINE


class TestTaskManager:
    """Tests for TaskManager"""
    
    def test_import(self):
        """Test TaskManager can be imported"""
        from src.borg.task_manager import TaskManager, get_task_manager
        assert TaskManager is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.borg.task_manager import get_task_manager
        tm1 = get_task_manager()
        tm2 = get_task_manager()
        assert tm1 is tm2
        
    def test_task_priority(self):
        """Test TaskPriority enum"""
        from src.borg.task_manager import TaskPriority
        assert TaskPriority.CRITICAL.value < TaskPriority.NORMAL.value
        assert TaskPriority.NORMAL.value < TaskPriority.LOW.value
        
    def test_task_status(self):
        """Test TaskStatus enum"""
        from src.borg.task_manager import TaskStatus
        assert TaskStatus.PENDING is not None
        assert TaskStatus.COMPLETED is not None
        
    def test_create_task(self):
        """Test task creation"""
        from src.borg.task_manager import SwarmTask, TaskPriority
        task = SwarmTask(
            task_id="",
            task_type="collect",
            target="city1",
            priority=TaskPriority.HIGH,
        )
        assert task.task_id  # Auto-generated
        assert task.task_type == "collect"
        
    def test_submit_task(self):
        """Test task submission"""
        from src.borg.task_manager import TaskManager, SwarmTask, TaskPriority
        tm = TaskManager()
        task = SwarmTask(
            task_id="",
            task_type="build",
            target="barracks",
            priority=TaskPriority.NORMAL,
        )
        task_id = tm.submit_task(task)
        assert task_id
        assert tm.get_task(task_id) is not None


class TestCollectiveMemory:
    """Tests for CollectiveMemory"""
    
    def test_import(self):
        """Test CollectiveMemory can be imported"""
        from src.borg.collective import CollectiveMemory, get_collective_memory
        assert CollectiveMemory is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.borg.collective import get_collective_memory
        cm1 = get_collective_memory()
        cm2 = get_collective_memory()
        assert cm1 is cm2
        
    def test_pattern_type(self):
        """Test PatternType enum"""
        from src.borg.collective import PatternType
        assert PatternType.TIMING is not None
        assert PatternType.COMBAT is not None
        
    def test_shared_pattern(self):
        """Test SharedPattern creation"""
        from src.borg.collective import SharedPattern, PatternType
        pattern = SharedPattern(
            pattern_id="",
            pattern_type=PatternType.EFFICIENCY,
            name="Test Pattern",
            description="A test pattern",
            data={"key": "value"},
            confidence=0.8,
        )
        assert pattern.pattern_id  # Auto-generated
        assert pattern.confidence == 0.8
        
    def test_add_find_pattern(self):
        """Test adding and finding patterns"""
        from src.borg.collective import CollectiveMemory, SharedPattern, PatternType
        cm = CollectiveMemory()
        
        pattern = SharedPattern(
            pattern_id="test123",
            pattern_type=PatternType.RESOURCE,
            name="Resource Pattern",
            description="Test",
            data={},
            confidence=0.9,
        )
        
        cm.add_pattern(pattern)
        found = cm.find_patterns(pattern_type=PatternType.RESOURCE)
        assert len(found) >= 1
        
    def test_base_patterns_initialized(self):
        """Test base patterns are initialized"""
        from src.borg.collective import CollectiveMemory
        cm = CollectiveMemory()
        stats = cm.get_statistics()
        assert stats["total_patterns"] >= 3  # Base patterns


class TestSwarmCoordinator:
    """Tests for SwarmCoordinator"""
    
    def test_import(self):
        """Test SwarmCoordinator can be imported"""
        from src.borg.coordinator import SwarmCoordinator, get_swarm_coordinator
        assert SwarmCoordinator is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.borg.coordinator import get_swarm_coordinator
        sc1 = get_swarm_coordinator()
        sc2 = get_swarm_coordinator()
        assert sc1 is sc2
        
    def test_coordination_strategy(self):
        """Test CoordinationStrategy enum"""
        from src.borg.coordinator import CoordinationStrategy
        assert CoordinationStrategy.INDEPENDENT is not None
        assert CoordinationStrategy.SWARM_ATTACK is not None
        
    def test_operation_type(self):
        """Test OperationType enum"""
        from src.borg.coordinator import OperationType
        assert OperationType.FARMING is not None
        assert OperationType.COORDINATED_ATTACK is not None
        
    def test_create_operation(self):
        """Test operation creation"""
        from src.borg.coordinator import (
            SwarmCoordinator, CoordinationStrategy, OperationType
        )
        coord = SwarmCoordinator()
        
        op = coord.create_operation(
            operation_type=OperationType.FARMING,
            name="Test Farm Op",
            strategy=CoordinationStrategy.INDEPENDENT,
            target={"location": "field1"},
        )
        
        assert op.operation_id
        assert op.name == "Test Farm Op"
        assert op.status == "pending"


class TestBorgModuleIntegration:
    """Integration tests for Borg module"""
    
    def test_all_imports(self):
        """Test all Borg module exports"""
        from src.borg import (
            SwarmCore,
            SwarmConfig,
            SwarmState,
            BorgAgent,
            AgentState,
            AgentCapability,
            TaskManager,
            SwarmTask,
            TaskPriority,
            TaskStatus,
            CollectiveMemory,
            SharedPattern,
            LearningEvent,
            SwarmCoordinator,
            CoordinationStrategy,
        )
        
        assert all([
            SwarmCore, SwarmConfig, SwarmState,
            BorgAgent, AgentState, AgentCapability,
            TaskManager, SwarmTask, TaskPriority, TaskStatus,
            CollectiveMemory, SharedPattern, LearningEvent,
            SwarmCoordinator, CoordinationStrategy,
        ])
        
    def test_swarm_with_agent(self):
        """Test swarm core with agent registration"""
        from src.borg.swarm_core import SwarmCore
        from src.borg.agent import BorgAgent, AgentConfig
        
        swarm = SwarmCore()
        swarm.start()
        
        agent = BorgAgent(
            config=AgentConfig(name="TestAgent"),
            swarm_core=swarm
        )
        
        assert agent.connect()
        assert agent.config.agent_id in swarm.get_agents()
        
        agent.disconnect()
        swarm.stop()
        
    def test_task_assignment(self):
        """Test task assignment to agent"""
        from src.borg.agent import BorgAgent, AgentConfig
        from src.borg.task_manager import SwarmTask, TaskPriority
        
        agent = BorgAgent(config=AgentConfig(name="TaskAgent"))
        agent.connect()
        
        task = {
            "task_id": "test_task",
            "task_type": "noop",
            "target": "test",
        }
        
        assert agent.assign_task(task)
        
        # Wait for task to complete
        time.sleep(0.2)
        
        status = agent.get_status()
        assert status.completed_tasks >= 1
        
        agent.disconnect()
