"""
Parallel QMIX Implementation for Mobile Crowdsensing
Optimized for multi-core CPUs and GPUs with comprehensive parallelization strategies
"""

import torch
import torch.nn as nn
import torch.optim as optim
import torch.multiprocessing as mp
import numpy as np
from collections import deque
import time
from typing import List, Tuple, Dict
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed


# Set device and enable optimizations
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Using device: {device}")

if torch.cuda.is_available():
    # Enable TF32 for better performance on Ampere GPUs
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True
    torch.backends.cudnn.benchmark = True
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    print(f"CUDA Cores available: {torch.cuda.get_device_properties(0).multi_processor_count}")


class PerformanceProfiler:
    """Tracks parallel performance metrics"""
    def __init__(self):
        self.timings = {}
        self.start_times = {}

    def start(self, name):
        self.start_times[name] = time.perf_counter()

    def end(self, name):
        if name in self.start_times:
            elapsed = time.perf_counter() - self.start_times[name]
            if name not in self.timings:
                self.timings[name] = []
            self.timings[name].append(elapsed)

    def get_stats(self):
        stats = {}
        for name, times in self.timings.items():
            stats[name] = {
                'mean': np.mean(times),
                'std': np.std(times),
                'min': np.min(times),
                'max': np.max(times),
                'total': np.sum(times)
            }
        return stats


class ParallelAgentNetwork(nn.Module):
    """
    Agent network optimized for parallel execution
    Uses vectorized operations and efficient memory layout
    """
    def __init__(self, state_dim, hidden_dim=64, window_size=8):
        super(ParallelAgentNetwork, self).__init__()
        self.fc1 = nn.Linear(state_dim, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        self.fc3 = nn.Linear(hidden_dim, window_size * 2)
        self.window_size = window_size

        # Initialize with Xavier initialization for better convergence
        nn.init.xavier_uniform_(self.fc1.weight)
        nn.init.xavier_uniform_(self.fc2.weight)
        nn.init.xavier_uniform_(self.fc3.weight)

    def forward(self, state):
        # Vectorized forward pass - supports batching
        x = torch.relu(self.fc1(state))
        x = torch.relu(self.fc2(x))
        q_values = self.fc3(x)
        return q_values.view(-1, self.window_size, 2)


class ParallelMixingNetwork(nn.Module):
    """
    Mixing network with GPU-optimized hypernetwork
    Maintains monotonicity constraint for IGM
    """
    def __init__(self, num_agents, state_dim, hidden_dim=32):
        super(ParallelMixingNetwork, self).__init__()
        self.num_agents = num_agents
        self.state_dim = state_dim

        # Hypernetworks for weight generation
        self.hyper_w1 = nn.Linear(state_dim, hidden_dim * num_agents)
        self.hyper_w2 = nn.Linear(state_dim, hidden_dim)

        # Bias generation networks
        self.hyper_b1 = nn.Linear(state_dim, hidden_dim)
        self.hyper_b2 = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1)
        )

    def forward(self, agent_q_values, state):
        batch_size = agent_q_values.shape[0]

        # Generate weights with monotonicity (abs ensures positive)
        w1 = torch.abs(self.hyper_w1(state))
        w1 = w1.view(batch_size, self.num_agents, -1)
        b1 = self.hyper_b1(state)

        # First layer mixing - optimized batch matrix multiplication
        agent_q_values_expanded = agent_q_values.unsqueeze(1)
        hidden = torch.bmm(agent_q_values_expanded, w1).squeeze(1) + b1
        hidden = torch.relu(hidden)

        # Second layer
        w2 = torch.abs(self.hyper_w2(state)).unsqueeze(-1)
        b2 = self.hyper_b2(state)

        q_total = torch.bmm(hidden.unsqueeze(1), w2).squeeze(-1) + b2
        return q_total


class VectorizedReplayBuffer:
    """
    Vectorized replay buffer with batched operations
    Optimized for GPU transfer and parallel sampling
    """
    def __init__(self, capacity=10000, device='cpu'):
        self.capacity = capacity
        self.device = device
        self.buffer = []
        self.position = 0

    def push(self, state, action, reward, next_state, done):
        """Store transition"""
        if len(self.buffer) < self.capacity:
            self.buffer.append(None)
        self.buffer[self.position] = (state, action, reward, next_state, done)
        self.position = (self.position + 1) % self.capacity

    def sample(self, batch_size):
        """Sample batch with vectorized operations"""
        indices = np.random.choice(len(self.buffer), batch_size, replace=False)
        batch = [self.buffer[idx] for idx in indices]

        # Stack into tensors
        states = torch.stack([torch.FloatTensor(s) for s, _, _, _, _ in batch]).to(self.device)
        actions = torch.stack([torch.LongTensor(a) for _, a, _, _, _ in batch]).to(self.device)
        rewards = torch.FloatTensor([r for _, _, r, _, _ in batch]).to(self.device)
        next_states = torch.stack([torch.FloatTensor(s) for _, _, _, s, _ in batch]).to(self.device)
        dones = torch.FloatTensor([d for _, _, _, _, d in batch]).to(self.device)

        return states, actions, rewards, next_states, dones

    def __len__(self):
        return len(self.buffer)


class ParallelQMIXAgent:
    """
    Parallel QMIX Agent with multi-threading and GPU acceleration
    Optimized for scalability and performance
    """
    def __init__(
        self,
        num_agents,
        state_dim,
        window_size=8,
        hidden_dim=64,
        lr=0.0005,
        gamma=0.99,
        buffer_capacity=10000,
        batch_size=32,
        target_update_freq=100,
        num_threads=None,
        device=None
    ):
        self.num_agents = num_agents
        self.state_dim = state_dim
        self.window_size = window_size
        self.gamma = gamma
        self.batch_size = batch_size
        self.target_update_freq = target_update_freq

        # Set device
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = device

        # Set number of threads for CPU operations
        if num_threads is not None:
            torch.set_num_threads(num_threads)

        # Create agent networks
        self.agent_networks = nn.ModuleList([
            ParallelAgentNetwork(state_dim, hidden_dim, window_size).to(self.device)
            for _ in range(num_agents)
        ])

        self.target_agent_networks = nn.ModuleList([
            ParallelAgentNetwork(state_dim, hidden_dim, window_size).to(self.device)
            for _ in range(num_agents)
        ])

        # Create mixing network
        self.mixing_network = ParallelMixingNetwork(
            num_agents, state_dim * num_agents, hidden_dim
        ).to(self.device)

        self.target_mixing_network = ParallelMixingNetwork(
            num_agents, state_dim * num_agents, hidden_dim
        ).to(self.device)

        # Optimizers
        agent_params = []
        for net in self.agent_networks:
            agent_params += list(net.parameters())

        self.optimizer = optim.Adam(
            agent_params + list(self.mixing_network.parameters()),
            lr=lr
        )

        # Replay buffer
        self.replay_buffer = VectorizedReplayBuffer(buffer_capacity, self.device)

        # Training counters
        self.update_count = 0
        self.epsilon = 1.0
        self.epsilon_min = 0.1
        self.epsilon_decay = 0.995

        # Performance profiler
        self.profiler = PerformanceProfiler()

        # Update target networks
        self.update_target_networks()

        # Thread pool for parallel action selection
        self.executor = ThreadPoolExecutor(max_workers=num_agents)

    def update_target_networks(self):
        """Copy weights to target networks"""
        for i in range(self.num_agents):
            self.target_agent_networks[i].load_state_dict(
                self.agent_networks[i].state_dict()
            )
        self.target_mixing_network.load_state_dict(
            self.mixing_network.state_dict()
        )

    def get_actions(self, states):
        """
        Get actions for all agents in parallel
        states: list of agent states
        """
        self.profiler.start('get_actions')

        with torch.no_grad():
            actions = []
            q_values_list = []

            # Parallel forward pass for all agents
            for i in range(self.num_agents):
                state_tensor = torch.FloatTensor(states[i]).flatten().unsqueeze(0).to(self.device)
                q_values = self.agent_networks[i](state_tensor)
                q_values_list.append(q_values)

                # Epsilon-greedy action selection
                if np.random.random() < self.epsilon:
                    action = np.random.randint(0, 2, size=self.window_size)
                else:
                    action = q_values.argmax(dim=-1).cpu().numpy().flatten()

                actions.append(action)

        self.profiler.end('get_actions')
        return actions

    def store_transition(self, states, actions, rewards, next_states, dones):
        """Store transition in replay buffer"""
        self.replay_buffer.push(states, actions, rewards, next_states, dones)

    def train_step(self):
        """
        Perform one training step with batched operations
        """
        if len(self.replay_buffer) < self.batch_size:
            return None

        self.profiler.start('train_step')

        # Sample batch
        states, actions, rewards, next_states, dones = self.replay_buffer.sample(self.batch_size)

        # Compute current Q values
        self.profiler.start('forward_pass')

        agent_q_values = []
        for i in range(self.num_agents):
            # Extract state for agent i
            if isinstance(states, list):
                agent_states = torch.stack([states[j][i] for j in range(self.batch_size)])
            else:
                agent_states = states[:, i, :]

            q_vals = self.agent_networks[i](agent_states)

            # Gather Q values for taken actions
            if isinstance(actions, list):
                agent_actions = torch.stack([actions[j][i] for j in range(self.batch_size)])
            else:
                agent_actions = actions[:, i, :]

            q_taken = q_vals.gather(-1, agent_actions.unsqueeze(-1)).squeeze(-1)
            q_taken = q_taken.mean(dim=-1)  # Average over window
            agent_q_values.append(q_taken)

        agent_q_values = torch.stack(agent_q_values, dim=1)

        # Mix Q values
        global_state = states.reshape(self.batch_size, -1)
        q_total = self.mixing_network(agent_q_values, global_state).squeeze(-1)

        self.profiler.end('forward_pass')

        # Compute target Q values
        self.profiler.start('target_computation')

        with torch.no_grad():
            target_agent_q_values = []
            for i in range(self.num_agents):
                if isinstance(next_states, list):
                    agent_next_states = torch.stack([next_states[j][i] for j in range(self.batch_size)])
                else:
                    agent_next_states = next_states[:, i, :]

                target_q_vals = self.target_agent_networks[i](agent_next_states)
                max_q = target_q_vals.max(dim=-1)[0].mean(dim=-1)
                target_agent_q_values.append(max_q)

            target_agent_q_values = torch.stack(target_agent_q_values, dim=1)
            next_global_state = next_states.reshape(self.batch_size, -1)
            target_q_total = self.target_mixing_network(target_agent_q_values, next_global_state).squeeze(-1)

            # Compute TD target
            rewards_mean = rewards if rewards.dim() == 1 else rewards.mean(dim=1)
            dones_mean = dones if dones.dim() == 1 else dones.max(dim=1)[0]
            target = rewards_mean + self.gamma * (1 - dones_mean) * target_q_total

        self.profiler.end('target_computation')

        # Compute loss
        self.profiler.start('backward_pass')
        loss = nn.functional.mse_loss(q_total, target)

        # Optimize
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.parameters(), 10.0)
        self.optimizer.step()
        self.profiler.end('backward_pass')

        # Update target networks periodically
        self.update_count += 1
        if self.update_count % self.target_update_freq == 0:
            self.update_target_networks()

        # Decay epsilon
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)

        self.profiler.end('train_step')

        return loss.item()

    def parameters(self):
        """Get all trainable parameters"""
        params = []
        for net in self.agent_networks:
            params += list(net.parameters())
        params += list(self.mixing_network.parameters())
        return params

    def save(self, filepath):
        """Save model"""
        torch.save({
            'agent_networks': [net.state_dict() for net in self.agent_networks],
            'mixing_network': self.mixing_network.state_dict(),
            'optimizer': self.optimizer.state_dict(),
            'epsilon': self.epsilon,
            'update_count': self.update_count
        }, filepath)

    def load(self, filepath):
        """Load model"""
        checkpoint = torch.load(filepath)
        for i, state_dict in enumerate(checkpoint['agent_networks']):
            self.agent_networks[i].load_state_dict(state_dict)
        self.mixing_network.load_state_dict(checkpoint['mixing_network'])
        self.optimizer.load_state_dict(checkpoint['optimizer'])
        self.epsilon = checkpoint['epsilon']
        self.update_count = checkpoint['update_count']
        self.update_target_networks()
class VectorizedReplayBuffer:
    """
    Vectorized experience replay buffer optimized for parallel sampling
    Uses efficient numpy operations and pre-allocated memory for GPU transfers
    """
    def __init__(self, capacity, state_dim, num_agents, window_size, batch_size=32):
        self.capacity = capacity
        self.state_dim = state_dim
        self.num_agents = num_agents
        self.window_size = window_size
        self.batch_size = batch_size
        self.size = 0
        self.position = 0

        # Pre-allocate memory for efficient vectorized operations
        self.states = np.zeros((capacity, num_agents, state_dim), dtype=np.float32)
        self.actions = np.zeros((capacity, num_agents, window_size), dtype=np.int64)
        self.rewards = np.zeros((capacity, num_agents), dtype=np.float32)
        self.next_states = np.zeros((capacity, num_agents, state_dim), dtype=np.float32)
        self.dones = np.zeros((capacity,), dtype=np.bool_)
        self.global_states = np.zeros((capacity, state_dim), dtype=np.float32)
        self.next_global_states = np.zeros((capacity, state_dim), dtype=np.float32)

        # Pre-allocated tensors for GPU transfer (avoid repeated allocation)
        self.device = device
        self._init_tensor_cache()

    def _init_tensor_cache(self):
        """Initialize tensor cache for efficient GPU transfers"""
        if self.device.type == 'cuda':
            # Pin memory for faster CPU->GPU transfers
            self.pinned_states = torch.zeros((self.batch_size, self.num_agents, self.state_dim),
                                            dtype=torch.float32).pin_memory()
            self.pinned_actions = torch.zeros((self.batch_size, self.num_agents, self.window_size),
                                             dtype=torch.long).pin_memory()
            self.pinned_rewards = torch.zeros((self.batch_size, self.num_agents),
                                             dtype=torch.float32).pin_memory()
            self.pinned_next_states = torch.zeros((self.batch_size, self.num_agents, self.state_dim),
                                                  dtype=torch.float32).pin_memory()
            self.pinned_dones = torch.zeros((self.batch_size,),
                                           dtype=torch.float32).pin_memory()
            self.pinned_global_states = torch.zeros((self.batch_size, self.state_dim),
                                                   dtype=torch.float32).pin_memory()
            self.pinned_next_global_states = torch.zeros((self.batch_size, self.state_dim),
                                                        dtype=torch.float32).pin_memory()

    def add(self, state, action, reward, next_state, done, global_state, next_global_state):
        """Add experience to buffer - vectorized across agents"""
        self.states[self.position] = state
        self.actions[self.position] = action
        self.rewards[self.position] = reward
        self.next_states[self.position] = next_state
        self.dones[self.position] = done
        self.global_states[self.position] = global_state
        self.next_global_states[self.position] = next_global_state

        self.position = (self.position + 1) % self.capacity
        self.size = min(self.size + 1, self.capacity)

    def sample(self, batch_size=None):
        """
        Vectorized batch sampling with efficient GPU transfer
        Returns pre-loaded GPU tensors when available
        """
        if batch_size is None:
            batch_size = self.batch_size

        # Vectorized random sampling
        indices = np.random.randint(0, self.size, size=batch_size)

        # Batch extract with fancy indexing (vectorized)
        batch_states = self.states[indices]
        batch_actions = self.actions[indices]
        batch_rewards = self.rewards[indices]
        batch_next_states = self.next_states[indices]
        batch_dones = self.dones[indices]
        batch_global_states = self.global_states[indices]
        batch_next_global_states = self.next_global_states[indices]

        # Efficient GPU transfer using pinned memory
        if self.device.type == 'cuda' and batch_size == self.batch_size:
            # Use pre-allocated pinned memory for efficient transfer
            self.pinned_states.copy_(torch.from_numpy(batch_states))
            self.pinned_actions.copy_(torch.from_numpy(batch_actions))
            self.pinned_rewards.copy_(torch.from_numpy(batch_rewards))
            self.pinned_next_states.copy_(torch.from_numpy(batch_next_states))
            self.pinned_dones.copy_(torch.from_numpy(batch_dones.astype(np.float32)))
            self.pinned_global_states.copy_(torch.from_numpy(batch_global_states))
            self.pinned_next_global_states.copy_(torch.from_numpy(batch_next_global_states))

            return (
                self.pinned_states.to(self.device, non_blocking=True),
                self.pinned_actions.to(self.device, non_blocking=True),
                self.pinned_rewards.to(self.device, non_blocking=True),
                self.pinned_next_states.to(self.device, non_blocking=True),
                self.pinned_dones.to(self.device, non_blocking=True),
                self.pinned_global_states.to(self.device, non_blocking=True),
                self.pinned_next_global_states.to(self.device, non_blocking=True)
            )
        else:
            # Standard transfer for non-standard batch sizes
            return (
                torch.FloatTensor(batch_states).to(self.device),
                torch.LongTensor(batch_actions).to(self.device),
                torch.FloatTensor(batch_rewards).to(self.device),
                torch.FloatTensor(batch_next_states).to(self.device),
                torch.FloatTensor(batch_dones.astype(np.float32)).to(self.device),
                torch.FloatTensor(batch_global_states).to(self.device),
                torch.FloatTensor(batch_next_global_states).to(self.device)
            )

    def __len__(self):
        return self.size


class AsyncAgentUpdater:
    """
    Asynchronous agent parameter update system
    Uses separate threads for gradient computation and parameter synchronization
    """
    def __init__(self, agent_networks: List[ParallelAgentNetwork], learning_rate=1e-3):
        self.agent_networks = agent_networks
        self.num_agents = len(agent_networks)

        # Create optimizers for each agent
        self.optimizers = [optim.Adam(net.parameters(), lr=learning_rate)
                          for net in agent_networks]

        # Gradient queues for async updates
        self.gradient_queues = [deque(maxlen=10) for _ in range(self.num_agents)]

        # Locks for thread-safe parameter updates
        self.param_locks = [threading.Lock() for _ in range(self.num_agents)]

        # Update counters
        self.update_counts = [0 for _ in range(self.num_agents)]

        # Worker threads
        self.update_threads = []
        self.stop_flag = threading.Event()

        # Performance tracking
        self.update_times = [deque(maxlen=100) for _ in range(self.num_agents)]

    def start_async_updates(self):
        """Start asynchronous update threads"""
        self.stop_flag.clear()

        for agent_id in range(self.num_agents):
            thread = threading.Thread(
                target=self._async_update_worker,
                args=(agent_id,),
                daemon=True
            )
            thread.start()
            self.update_threads.append(thread)

    def _async_update_worker(self, agent_id):
        """Worker thread for asynchronous parameter updates"""
        while not self.stop_flag.is_set():
            if len(self.gradient_queues[agent_id]) > 0:
                start_time = time.perf_counter()

                # Get gradient update
                grad_dict = self.gradient_queues[agent_id].popleft()

                # Apply gradients with lock
                with self.param_locks[agent_id]:
                    self.optimizers[agent_id].zero_grad()

                    # Apply accumulated gradients
                    for name, param in self.agent_networks[agent_id].named_parameters():
                        if name in grad_dict:
                            param.grad = grad_dict[name].clone()

                    self.optimizers[agent_id].step()
                    self.update_counts[agent_id] += 1

                # Track update time
                elapsed = time.perf_counter() - start_time
                self.update_times[agent_id].append(elapsed)
            else:
                time.sleep(0.001)  # Small sleep to avoid busy waiting

    def queue_gradients(self, agent_id, gradients):
        """Queue gradients for asynchronous update"""
        self.gradient_queues[agent_id].append(gradients)

    def sync_all_agents(self):
        """Synchronize all agent updates - wait for queues to drain"""
        while any(len(q) > 0 for q in self.gradient_queues):
            time.sleep(0.001)

    def stop_async_updates(self):
        """Stop asynchronous update threads"""
        self.stop_flag.set()
        for thread in self.update_threads:
            thread.join(timeout=1.0)
        self.update_threads.clear()

    def get_update_stats(self):
        """Get statistics about asynchronous updates"""
        stats = {}
        for agent_id in range(self.num_agents):
            if len(self.update_times[agent_id]) > 0:
                times = list(self.update_times[agent_id])
                stats[f'agent_{agent_id}'] = {
                    'update_count': self.update_counts[agent_id],
                    'avg_update_time': np.mean(times),
                    'queue_length': len(self.gradient_queues[agent_id])
                }
        return stats


class ParallelQMIX:
    """
    Parallel QMIX implementation with batch-parallel training
    Combines vectorized operations, async updates, and performance profiling
    """
    def __init__(self, num_agents, state_dim, hidden_dim=64, window_size=8,
                 buffer_capacity=100000, batch_size=32, learning_rate=1e-3,
                 gamma=0.99, target_update_freq=200, enable_profiling=True):

        self.num_agents = num_agents
        self.state_dim = state_dim
        self.window_size = window_size
        self.batch_size = batch_size
        self.gamma = gamma
        self.target_update_freq = target_update_freq
        self.enable_profiling = enable_profiling

        # Initialize networks
        self.agent_networks = [ParallelAgentNetwork(state_dim, hidden_dim, window_size).to(device)
                              for _ in range(num_agents)]
        self.target_agent_networks = [ParallelAgentNetwork(state_dim, hidden_dim, window_size).to(device)
                                      for _ in range(num_agents)]

        # Initialize mixing networks
        self.mixing_network = ParallelMixingNetwork(num_agents, state_dim).to(device)
        self.target_mixing_network = ParallelMixingNetwork(num_agents, state_dim).to(device)

        # Copy parameters to target networks
        for i in range(num_agents):
            self.target_agent_networks[i].load_state_dict(self.agent_networks[i].state_dict())
        self.target_mixing_network.load_state_dict(self.mixing_network.state_dict())

        # Vectorized replay buffer
        self.replay_buffer = VectorizedReplayBuffer(
            buffer_capacity, state_dim, num_agents, window_size, batch_size
        )

        # Asynchronous agent updater
        self.async_updater = AsyncAgentUpdater(self.agent_networks, learning_rate)

        # Mixing network optimizer
        self.mixing_optimizer = optim.Adam(self.mixing_network.parameters(), lr=learning_rate)

        # Performance profiler
        self.profiler = PerformanceProfiler() if enable_profiling else None

        # Training metrics
        self.train_step = 0
        self.episode_count = 0
        self.losses = deque(maxlen=100)

        # Enable mixed precision training for better performance
        self.scaler = torch.cuda.amp.GradScaler() if device.type == 'cuda' else None

    def select_actions(self, states, epsilon=0.1):
        """
        Vectorized action selection for all agents
        Uses epsilon-greedy exploration
        """
        if self.enable_profiling:
            self.profiler.start('action_selection')

        with torch.no_grad():
            # Convert to tensor and batch process
            states_tensor = torch.FloatTensor(states).to(device)

            # Parallel forward pass for all agents
            all_q_values = []
            for i, agent_net in enumerate(self.agent_networks):
                q_values = agent_net(states_tensor[i].unsqueeze(0))
                all_q_values.append(q_values)

            # Stack and process
            q_values_stacked = torch.cat(all_q_values, dim=0)

            # Epsilon-greedy action selection (vectorized)
            actions = torch.zeros(self.num_agents, self.window_size, dtype=torch.long)

            for i in range(self.num_agents):
                for w in range(self.window_size):
                    if np.random.random() < epsilon:
                        actions[i, w] = np.random.randint(0, 2)
                    else:
                        actions[i, w] = q_values_stacked[i, w].argmax().item()

        if self.enable_profiling:
            self.profiler.end('action_selection')

        return actions.cpu().numpy()

    def batch_train(self, num_batches=1):
        """
        Batch-parallel training loop
        Processes multiple batches in parallel on GPU
        """
        if len(self.replay_buffer) < self.batch_size:
            return None

        if self.enable_profiling:
            self.profiler.start('batch_train')

        total_loss = 0.0

        for _ in range(num_batches):
            # Sample batch (vectorized)
            if self.enable_profiling:
                self.profiler.start('sample_batch')

            states, actions, rewards, next_states, dones, global_states, next_global_states = \
                self.replay_buffer.sample(self.batch_size)

            if self.enable_profiling:
                self.profiler.end('sample_batch')

            # Compute loss with mixed precision
            if self.enable_profiling:
                self.profiler.start('forward_pass')

            if self.scaler is not None:
                with torch.cuda.amp.autocast():
                    loss = self._compute_loss(states, actions, rewards, next_states,
                                             dones, global_states, next_global_states)
            else:
                loss = self._compute_loss(states, actions, rewards, next_states,
                                         dones, global_states, next_global_states)

            if self.enable_profiling:
                self.profiler.end('forward_pass')

            # Backward pass
            if self.enable_profiling:
                self.profiler.start('backward_pass')

            self.mixing_optimizer.zero_grad()

            # Zero gradients for all agent networks
            for opt in self.async_updater.optimizers:
                opt.zero_grad()

            if self.scaler is not None:
                self.scaler.scale(loss).backward()
                self.scaler.step(self.mixing_optimizer)
                self.scaler.update()
            else:
                loss.backward()
                self.mixing_optimizer.step()

            # Queue gradients for asynchronous agent updates
            for i, agent_net in enumerate(self.agent_networks):
                grad_dict = {}
                for name, param in agent_net.named_parameters():
                    if param.grad is not None:
                        grad_dict[name] = param.grad.clone()
                self.async_updater.queue_gradients(i, grad_dict)

            if self.enable_profiling:
                self.profiler.end('backward_pass')

            total_loss += loss.item()
            self.losses.append(loss.item())
            self.train_step += 1

            # Update target networks
            if self.train_step % self.target_update_freq == 0:
                self._update_target_networks()

        if self.enable_profiling:
            self.profiler.end('batch_train')

        avg_loss = total_loss / num_batches
        return avg_loss

    def _compute_loss(self, states, actions, rewards, next_states, dones,
                     global_states, next_global_states):
        """
        Compute QMIX loss with vectorized operations
        """
        batch_size = states.shape[0]

        # Compute current Q-values for each agent (parallelized)
        current_q_values = []
        for i in range(self.num_agents):
            q_vals = self.agent_networks[i](states[:, i, :])
            # Gather Q-values for taken actions
            agent_actions = actions[:, i, :]
            q_vals_taken = q_vals.gather(2, agent_actions.unsqueeze(-1)).squeeze(-1)
            current_q_values.append(q_vals_taken.mean(dim=1))

        current_q_values = torch.stack(current_q_values, dim=1)

        # Mix current Q-values
        current_q_total = self.mixing_network(current_q_values, global_states).squeeze(-1)

        # Compute target Q-values (no gradient)
        with torch.no_grad():
            next_q_values = []
            for i in range(self.num_agents):
                next_q_vals = self.target_agent_networks[i](next_states[:, i, :])
                next_q_vals_max = next_q_vals.max(dim=2)[0].mean(dim=1)
                next_q_values.append(next_q_vals_max)

            next_q_values = torch.stack(next_q_values, dim=1)
            next_q_total = self.target_mixing_network(next_q_values, next_global_states).squeeze(-1)

            # Compute target
            target_q_total = rewards.mean(dim=1) + self.gamma * (1 - dones) * next_q_total

        # TD loss
        loss = nn.MSELoss()(current_q_total, target_q_total)

        return loss

    def _update_target_networks(self):
        """Update target networks"""
        for i in range(self.num_agents):
            self.target_agent_networks[i].load_state_dict(self.agent_networks[i].state_dict())
        self.target_mixing_network.load_state_dict(self.mixing_network.state_dict())

    def train_parallel(self, env, num_episodes=1000, max_steps=100,
                      num_parallel_batches=4, print_every=10):
        """
        Main parallel training loop with profiling
        """
        # Start async updater
        self.async_updater.start_async_updates()

        try:
            for episode in range(num_episodes):
                if self.enable_profiling:
                    self.profiler.start('episode')

                # Environment rollout
                episode_reward = 0
                states = env.reset()

                for step in range(max_steps):
                    # Action selection
                    epsilon = max(0.01, 1.0 - episode / (num_episodes * 0.6))
                    actions = self.select_actions(states, epsilon)

                    # Environment step
                    next_states, rewards, dones, info = env.step(actions)

                    # Store experience
                    global_state = np.mean(states, axis=0)
                    next_global_state = np.mean(next_states, axis=0)

                    self.replay_buffer.add(
                        states, actions, rewards, next_states,
                        dones.any(), global_state, next_global_state
                    )

                    episode_reward += rewards.sum()
                    states = next_states

                    if dones.any():
                        break

                # Batch parallel training
                if len(self.replay_buffer) >= self.batch_size:
                    loss = self.batch_train(num_batches=num_parallel_batches)

                self.episode_count += 1

                if self.enable_profiling:
                    self.profiler.end('episode')

                # Logging
                if episode % print_every == 0:
                    avg_loss = np.mean(self.losses) if len(self.losses) > 0 else 0.0
                    print(f"Episode {episode}, Reward: {episode_reward:.2f}, "
                          f"Loss: {avg_loss:.4f}, Buffer: {len(self.replay_buffer)}")

                    if self.enable_profiling:
                        print("\n--- Performance Stats ---")
                        stats = self.profiler.get_stats()
                        for key, value in stats.items():
                            print(f"{key}: {value['mean']*1000:.2f}ms ± {value['std']*1000:.2f}ms")

                        # Async update stats
                        async_stats = self.async_updater.get_update_stats()
                        print("\n--- Async Update Stats ---")
                        for agent_id, agent_stats in async_stats.items():
                            print(f"{agent_id}: {agent_stats['update_count']} updates, "
                                  f"{agent_stats['avg_update_time']*1000:.2f}ms avg, "
                                  f"queue: {agent_stats['queue_length']}")
                        print()

        finally:
            # Clean up
            self.async_updater.stop_async_updates()

    def save_model(self, path):
        """Save model parameters"""
        checkpoint = {
            'agent_networks': [net.state_dict() for net in self.agent_networks],
            'mixing_network': self.mixing_network.state_dict(),
            'train_step': self.train_step,
            'episode_count': self.episode_count
        }
        torch.save(checkpoint, path)

    def load_model(self, path):
        """Load model parameters"""
        checkpoint = torch.load(path, map_location=device)
        for i, state_dict in enumerate(checkpoint['agent_networks']):
            self.agent_networks[i].load_state_dict(state_dict)
            self.target_agent_networks[i].load_state_dict(state_dict)
        self.mixing_network.load_state_dict(checkpoint['mixing_network'])
        self.target_mixing_network.load_state_dict(checkpoint['mixing_network'])
        self.train_step = checkpoint.get('train_step', 0)
        self.episode_count = checkpoint.get('episode_count', 0)


# Example usage and testing
if __name__ == "__main__":
    print("Parallel QMIX Implementation")
    print(f"Device: {device}")

    # Simple mock environment for testing
    class MockEnv:
        def __init__(self, num_agents, state_dim):
            self.num_agents = num_agents
            self.state_dim = state_dim

        def reset(self):
            return np.random.randn(self.num_agents, self.state_dim).astype(np.float32)

        def step(self, actions):
            next_states = np.random.randn(self.num_agents, self.state_dim).astype(np.float32)
            rewards = np.random.randn(self.num_agents).astype(np.float32)
            dones = np.random.rand(self.num_agents) > 0.95
            return next_states, rewards, dones, {}

    # Test configuration
    num_agents = 5
    state_dim = 20

    env = MockEnv(num_agents, state_dim)
    qmix = ParallelQMIX(
        num_agents=num_agents,
        state_dim=state_dim,
        hidden_dim=64,
        window_size=8,
        buffer_capacity=10000,
        batch_size=32,
        learning_rate=1e-3,
        enable_profiling=True
    )

    print(f"\nTraining {num_agents} agents with state dimension {state_dim}")
    print("Features:")
    print("  ✓ Vectorized Replay Buffer with pinned memory")
    print("  ✓ Batch-Parallel Training Loop")
    print("  ✓ Asynchronous Agent Updates")
    print("  ✓ Performance Profiling Hooks")
    print("\nStarting training...")

    qmix.train_parallel(env, num_episodes=100, max_steps=50,
                       num_parallel_batches=4, print_every=10)

    print("\nTraining complete!")
    print("\nFinal Performance Summary:")
    stats = qmix.profiler.get_stats()
    for key, value in stats.items():
        print(f"{key}:")
        print(f"  Mean: {value['mean']*1000:.2f}ms")
        print(f"  Total: {value['total']:.2f}s")
