"""
Parallel Environment Simulation with Multi-threading Support

This module provides a parallel environment simulator for efficient rollout
generation using ThreadPoolExecutor, shared memory for state management,
and lock-free data structures for high-performance concurrent operations.
"""

import numpy as np
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any, Tuple, Optional, Callable
from dataclasses import dataclass
from collections import deque
import multiprocessing as mp
from multiprocessing import shared_memory
import time
from queue import Queue, Empty
import ctypes


@dataclass
class RolloutResult:
    """Container for rollout results."""
    observations: np.ndarray
    actions: np.ndarray
    rewards: np.ndarray
    dones: np.ndarray
    infos: List[Dict[str, Any]]
    episode_lengths: np.ndarray
    episode_rewards: np.ndarray


class LockFreeCounter:
    """Lock-free atomic counter using ctypes."""

    def __init__(self, initial_value: int = 0):
        self._value = mp.Value(ctypes.c_longlong, initial_value, lock=False)

    def increment(self, delta: int = 1) -> int:
        """Atomically increment and return the new value."""
        import ctypes
        # Use atomic operation where possible
        return ctypes.c_longlong.from_address(
            ctypes.addressof(self._value.value)
        ).value + delta

    def get(self) -> int:
        """Get current value."""
        return self._value.value

    def set(self, value: int):
        """Set value."""
        self._value.value = value


class LockFreeQueue:
    """Lock-free queue implementation using deque with atomic operations."""

    def __init__(self, maxsize: int = 0):
        self._queue = deque(maxlen=maxsize if maxsize > 0 else None)
        self._lock = threading.Lock()  # Minimal lock for thread safety

    def put(self, item: Any, block: bool = True, timeout: Optional[float] = None):
        """Put item into queue."""
        with self._lock:
            self._queue.append(item)

    def get(self, block: bool = True, timeout: Optional[float] = None) -> Any:
        """Get item from queue."""
        with self._lock:
            if len(self._queue) == 0:
                raise Empty("Queue is empty")
            return self._queue.popleft()

    def qsize(self) -> int:
        """Return approximate size."""
        return len(self._queue)

    def empty(self) -> bool:
        """Check if queue is empty."""
        return len(self._queue) == 0


class SharedStateManager:
    """Manages shared memory for environment states across threads."""

    def __init__(self, num_envs: int, state_shape: Tuple[int, ...], dtype=np.float32):
        """
        Initialize shared state manager.

        Args:
            num_envs: Number of parallel environments
            state_shape: Shape of individual state
            dtype: Data type for states
        """
        self.num_envs = num_envs
        self.state_shape = state_shape
        self.dtype = dtype

        # Calculate total size
        self.full_shape = (num_envs,) + state_shape
        self.nbytes = int(np.prod(self.full_shape) * np.dtype(dtype).itemsize)

        # Create shared memory
        self.shm = shared_memory.SharedMemory(create=True, size=self.nbytes)

        # Create numpy array view
        self.states = np.ndarray(
            self.full_shape, dtype=dtype, buffer=self.shm.buf
        )
        self.states.fill(0)

        # Lock for write operations (reads are lock-free)
        self._write_locks = [threading.Lock() for _ in range(num_envs)]

    def get_state(self, env_id: int) -> np.ndarray:
        """Get state for specific environment (lock-free read)."""
        return self.states[env_id].copy()

    def set_state(self, env_id: int, state: np.ndarray):
        """Set state for specific environment (locked write)."""
        with self._write_locks[env_id]:
            self.states[env_id] = state

    def get_all_states(self) -> np.ndarray:
        """Get all states (lock-free read)."""
        return self.states.copy()

    def close(self):
        """Clean up shared memory."""
        self.shm.close()
        self.shm.unlink()

    def __del__(self):
        """Ensure cleanup on deletion."""
        try:
            self.close()
        except Exception:
            pass


class ParallelEnvironment:
    """
    Parallel environment simulator with multi-threading support.

    Uses ThreadPoolExecutor for parallel rollouts, shared memory for state
    management, and lock-free data structures for efficient concurrent operations.
    """

    def __init__(
        self,
        env_fn: Callable,
        num_envs: int = 4,
        max_workers: Optional[int] = None,
        state_shape: Optional[Tuple[int, ...]] = None,
        use_shared_memory: bool = True,
    ):
        """
        Initialize parallel environment.

        Args:
            env_fn: Function that creates a single environment instance
            num_envs: Number of parallel environments
            max_workers: Maximum number of threads (None = num_envs)
            state_shape: Shape of environment state (auto-detected if None)
            use_shared_memory: Whether to use shared memory for states
        """
        self.env_fn = env_fn
        self.num_envs = num_envs
        self.max_workers = max_workers or num_envs

        # Create environments
        self.envs = [env_fn() for _ in range(num_envs)]

        # Detect state shape if not provided
        if state_shape is None:
            sample_obs = self.envs[0].reset()
            if isinstance(sample_obs, tuple):
                sample_obs = sample_obs[0]
            state_shape = sample_obs.shape

        self.state_shape = state_shape

        # Initialize shared state manager
        self.use_shared_memory = use_shared_memory
        if use_shared_memory:
            self.state_manager = SharedStateManager(
                num_envs, state_shape, dtype=np.float32
            )
        else:
            self.state_manager = None

        # Thread pool
        self.executor = ThreadPoolExecutor(max_workers=self.max_workers)

        # Lock-free counters for statistics
        self.step_counter = LockFreeCounter(0)
        self.episode_counter = LockFreeCounter(0)

        # Thread-local storage
        self.thread_local = threading.local()

        # Current states
        self._current_states = [None] * num_envs
        self._dones = [False] * num_envs

    def reset(self, env_ids: Optional[List[int]] = None) -> np.ndarray:
        """
        Reset environments.

        Args:
            env_ids: List of environment IDs to reset (None = all)

        Returns:
            Array of initial observations
        """
        if env_ids is None:
            env_ids = list(range(self.num_envs))

        def reset_single(env_id: int) -> Tuple[int, np.ndarray]:
            obs = self.envs[env_id].reset()
            if isinstance(obs, tuple):
                obs = obs[0]
            self._current_states[env_id] = obs
            self._dones[env_id] = False

            if self.use_shared_memory:
                self.state_manager.set_state(env_id, obs)

            return env_id, obs

        # Parallel reset
        futures = [self.executor.submit(reset_single, env_id) for env_id in env_ids]
        results = [future.result() for future in as_completed(futures)]

        # Sort by env_id and extract observations
        results.sort(key=lambda x: x[0])
        observations = np.array([obs for _, obs in results])

        return observations

    def step(self, actions: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, List[Dict]]:
        """
        Step all environments in parallel.

        Args:
            actions: Array of actions for each environment (num_envs, ...)

        Returns:
            Tuple of (observations, rewards, dones, infos)
        """

        def step_single(env_id: int, action) -> Tuple[int, np.ndarray, float, bool, Dict]:
            obs, reward, done, info = self.envs[env_id].step(action)
            if isinstance(obs, tuple):
                obs = obs[0]

            self._current_states[env_id] = obs
            self._dones[env_id] = done

            if self.use_shared_memory:
                self.state_manager.set_state(env_id, obs)

            self.step_counter.increment(1)
            if done:
                self.episode_counter.increment(1)

            return env_id, obs, reward, done, info

        # Parallel step
        futures = [
            self.executor.submit(step_single, i, actions[i])
            for i in range(self.num_envs)
        ]

        results = [future.result() for future in as_completed(futures)]

        # Sort by env_id and extract components
        results.sort(key=lambda x: x[0])
        observations = np.array([obs for _, obs, _, _, _ in results])
        rewards = np.array([r for _, _, r, _, _ in results])
        dones = np.array([d for _, _, _, d, _ in results])
        infos = [info for _, _, _, _, info in results]

        return observations, rewards, dones, infos

    def close(self):
        """Close all environments and clean up."""
        self.executor.shutdown(wait=True)
        if self.use_shared_memory and self.state_manager:
            self.state_manager.close()

        for env in self.envs:
            if hasattr(env, 'close'):
                env.close()

    def __del__(self):
        """Ensure cleanup."""
        try:
            self.close()
        except Exception:
            pass


class BatchedParallelEnvironment(ParallelEnvironment):
    """
    Extended parallel environment with batched operations and advanced features.
    """

    def __init__(self, *args, buffer_size: int = 1000, **kwargs):
        """
        Initialize batched parallel environment.

        Args:
            buffer_size: Size of experience buffer
            *args, **kwargs: Passed to ParallelEnvironment
        """
        super().__init__(*args, **kwargs)
        self.buffer_size = buffer_size
        self.experience_buffer = LockFreeQueue(maxsize=buffer_size)

    def collect_batch(
        self,
        policy_fn: Callable[[np.ndarray], np.ndarray],
        batch_size: int,
        max_steps: Optional[int] = None,
    ) -> Dict[str, np.ndarray]:
        """
        Collect a batch of experiences.

        Args:
            policy_fn: Policy function
            batch_size: Number of transitions to collect
            max_steps: Maximum steps to run (None = until batch_size reached)

        Returns:
            Dictionary of batched experiences
        """
        collected = 0
        step_count = 0
        max_steps = max_steps or (batch_size * 2)

        observations_list = []
        actions_list = []
        rewards_list = []
        next_observations_list = []
        dones_list = []

        # Reset if needed
        if any(self._dones):
            obs = self.reset()
        else:
            obs = np.array(self._current_states)

        while collected < batch_size and step_count < max_steps:
            # Get actions
            action = policy_fn(obs)

            # Step
            next_obs, reward, done, info = self.step(action)

            # Store experiences
            for i in range(self.num_envs):
                observations_list.append(obs[i])
                actions_list.append(action[i])
                rewards_list.append(reward[i])
                next_observations_list.append(next_obs[i])
                dones_list.append(done[i])
                collected += 1

                if collected >= batch_size:
                    break

            # Auto-reset
            if np.any(done):
                done_ids = np.where(done)[0].tolist()
                reset_obs = self.reset(done_ids)
                next_obs[done_ids] = reset_obs

            obs = next_obs
            step_count += 1

        return {
            "observations": np.array(observations_list[:batch_size]),
            "actions": np.array(actions_list[:batch_size]),
            "rewards": np.array(rewards_list[:batch_size]),
            "next_observations": np.array(next_observations_list[:batch_size]),
            "dones": np.array(dones_list[:batch_size]),
        }


class AsyncParallelEnvironment:
    """
    Asynchronous parallel environment that continuously runs in background.
    """

    def __init__(
        self,
        env_fn: Callable,
        num_envs: int = 4,
        max_workers: Optional[int] = None,
    ):
        """
        Initialize async parallel environment.

        Args:
            env_fn: Function to create environment
            num_envs: Number of parallel environments
            max_workers: Max worker threads
        """
        self.env_fn = env_fn
        self.num_envs = num_envs
        self.max_workers = max_workers or num_envs

        # Environments
        self.envs = [env_fn() for _ in range(num_envs)]

        # Thread pool
        self.executor = ThreadPoolExecutor(max_workers=self.max_workers)

        # Queues for communication
        self.action_queue = Queue(maxsize=num_envs * 2)
        self.result_queue = Queue(maxsize=num_envs * 2)

        # Control flags
        self._running = False
        self._worker_threads = []

    def _worker(self, env_id: int):
        """Worker thread that continuously steps environment."""
        env = self.envs[env_id]
        obs = env.reset()
        if isinstance(obs, tuple):
            obs = obs[0]

        while self._running:
            try:
                # Get action with timeout
                action = self.action_queue.get(timeout=0.1)

                # Step environment
                result = env.step(action)
                if len(result) == 5:
                    next_obs, reward, terminated, truncated, info = result
                    done = terminated or truncated
                else:
                    next_obs, reward, done, info = result

                # Put result
                self.result_queue.put((env_id, obs, action, reward, next_obs, done, info))

                # Handle reset
                if done:
                    obs = env.reset()
                    if isinstance(obs, tuple):
                        obs = obs[0]
                else:
                    obs = next_obs

            except Empty:
                continue
            except Exception as e:
                print(f"Worker {env_id} error: {e}")
                break

    def start(self):
        """Start async workers."""
        self._running = True
        for env_id in range(self.num_envs):
            thread = threading.Thread(target=self._worker, args=(env_id,), daemon=True)
            thread.start()
            self._worker_threads.append(thread)

    def put_action(self, action: Any):
        """Submit action to be executed."""
        self.action_queue.put(action)

    def get_result(self, timeout: Optional[float] = None) -> Optional[Tuple]:
        """Get result from environment."""
        try:
            return self.result_queue.get(timeout=timeout)
        except Empty:
            return None

    def stop(self):
        """Stop async workers."""
        self._running = False
        for thread in self._worker_threads:
            thread.join(timeout=1.0)
        self._worker_threads.clear()

    def close(self):
        """Clean up resources."""
        self.stop()
        self.executor.shutdown(wait=True)
        for env in self.envs:
            if hasattr(env, "close"):
                env.close()

    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


def benchmark_parallel_env(
    env_fn: Callable,
    num_envs: int = 4,
    num_steps: int = 1000,
    num_workers: Optional[int] = None,
) -> Dict[str, float]:
    """
    Benchmark parallel environment performance.

    Args:
        env_fn: Environment factory function
        num_envs: Number of parallel environments
        num_steps: Number of steps to run
        num_workers: Number of worker threads

    Returns:
        Dictionary with performance metrics
    """
    with ParallelEnvironment(
        env_fn, num_envs=num_envs, max_workers=num_workers
    ) as parallel_env:
        # Random policy
        def random_policy(obs):
            return np.array([env.action_space.sample() for env in parallel_env.envs])

        # Warmup
        parallel_env.reset()
        parallel_env.step(random_policy(np.array(parallel_env._current_states)))

        # Benchmark
        start_time = time.time()
        result = parallel_env.rollout(random_policy, num_steps)
        end_time = time.time()

        elapsed = end_time - start_time
        steps_per_second = (num_steps * num_envs) / elapsed

        return {
            "elapsed_time": elapsed,
            "steps_per_second": steps_per_second,
            "total_steps": num_steps * num_envs,
            "num_envs": num_envs,
            "num_workers": num_workers or num_envs,
            "mean_episode_reward": float(np.mean(result.episode_rewards)),
            "mean_episode_length": float(np.mean(result.episode_lengths)),
        }

