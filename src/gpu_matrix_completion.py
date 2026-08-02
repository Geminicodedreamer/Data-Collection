"""
GPU-Accelerated Matrix Completion Module using PyTorch CUDA Operations

This module provides efficient matrix completion algorithms using GPU acceleration
including batched SVD computation, parallel low-rank approximation, and memory-efficient
implementations.
"""

import torch
import torch.nn.functional as F
from typing import Optional, Tuple, Union
import warnings


class GPUMatrixCompletion:
    """
    GPU-accelerated matrix completion using low-rank approximation and SVD.

    This class provides methods for completing partially observed matrices using
    iterative low-rank approximation with GPU acceleration.
    """

    def __init__(self, device: Optional[Union[str, torch.device]] = None):
        """
        Initialize the GPU matrix completion module.

        Args:
            device: Device to use for computation. If None, uses CUDA if available.
        """
        if device is None:
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        else:
            self.device = torch.device(device)

        if self.device.type == 'cpu':
            warnings.warn("CUDA not available, falling back to CPU computation")

    def batched_svd(
        self,
        matrices: torch.Tensor,
        rank: Optional[int] = None,
        full_matrices: bool = False
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Compute batched SVD for multiple matrices in parallel.

        Args:
            matrices: Tensor of shape (batch_size, m, n)
            rank: If specified, only compute top-k singular values/vectors
            full_matrices: If True, compute full SVD; if False, compute reduced SVD

        Returns:
            Tuple of (U, S, Vh) where:
                U: Left singular vectors (batch_size, m, k)
                S: Singular values (batch_size, k)
                Vh: Right singular vectors transposed (batch_size, k, n)
        """
        matrices = matrices.to(self.device)
        batch_size, m, n = matrices.shape

        # Compute SVD for each matrix in the batch
        U, S, Vh = torch.linalg.svd(matrices, full_matrices=full_matrices)

        # Truncate to specified rank if provided
        if rank is not None:
            k = min(rank, min(m, n))
            U = U[:, :, :k]
            S = S[:, :k]
            Vh = Vh[:, :k, :]

        return U, S, Vh

    def low_rank_approximation(
        self,
        matrices: torch.Tensor,
        rank: int
    ) -> torch.Tensor:
        """
        Compute low-rank approximation of matrices using truncated SVD.

        Args:
            matrices: Tensor of shape (batch_size, m, n) or (m, n)
            rank: Target rank for approximation

        Returns:
            Low-rank approximation of input matrices
        """
        is_single = matrices.ndim == 2
        if is_single:
            matrices = matrices.unsqueeze(0)

        matrices = matrices.to(self.device)

        # Compute batched SVD
        U, S, Vh = self.batched_svd(matrices, rank=rank)

        # Reconstruct low-rank approximation: U @ diag(S) @ Vh
        # Using einsum for efficient batched matrix multiplication
        approximation = torch.einsum('bik,bk,bkj->bij', U, S, Vh)

        if is_single:
            approximation = approximation.squeeze(0)

        return approximation

    def parallel_low_rank_approximation(
        self,
        matrices: torch.Tensor,
        ranks: torch.Tensor
    ) -> torch.Tensor:
        """
        Compute low-rank approximations with different ranks for each matrix in parallel.

        Args:
            matrices: Tensor of shape (batch_size, m, n)
            ranks: Tensor of shape (batch_size,) with rank for each matrix

        Returns:
            Batched low-rank approximations with varying ranks
        """
        matrices = matrices.to(self.device)
        ranks = ranks.to(self.device)
        batch_size, m, n = matrices.shape

        # Compute full SVD once for all matrices
        max_rank = int(ranks.max().item())
        max_rank = min(max_rank, min(m, n))

        U, S, Vh = self.batched_svd(matrices, rank=max_rank)

        # Create mask for each rank
        result = torch.zeros_like(matrices)

        for i in range(batch_size):
            rank_i = int(ranks[i].item())
            rank_i = min(rank_i, max_rank)

            # Select top rank_i components
            U_i = U[i, :, :rank_i]
            S_i = S[i, :rank_i]
            Vh_i = Vh[i, :rank_i, :]

            # Reconstruct
            result[i] = U_i @ torch.diag(S_i) @ Vh_i

        return result

    def matrix_completion(
        self,
        observed_matrix: torch.Tensor,
        mask: torch.Tensor,
        rank: int,
        max_iter: int = 100,
        tol: float = 1e-5,
        learning_rate: float = 0.01
    ) -> Tuple[torch.Tensor, dict]:
        """
        Complete a partially observed matrix using iterative low-rank approximation.

        Args:
            observed_matrix: Partially observed matrix (m, n)
            mask: Binary mask (m, n) where 1 indicates observed entry
            rank: Target rank for completion
            max_iter: Maximum number of iterations
            tol: Convergence tolerance
            learning_rate: Learning rate for gradient updates

        Returns:
            Tuple of (completed_matrix, info_dict) where info_dict contains
            convergence information
        """
        observed_matrix = observed_matrix.to(self.device)
        mask = mask.to(self.device).float()

        m, n = observed_matrix.shape
        rank = min(rank, min(m, n))

        # Initialize with zeros for unobserved entries
        completed = observed_matrix.clone()

        losses = []
        for iteration in range(max_iter):
            # Compute low-rank approximation
            low_rank = self.low_rank_approximation(completed, rank)

            # Update only unobserved entries
            completed = mask * observed_matrix + (1 - mask) * low_rank

            # Compute reconstruction error on observed entries
            loss = torch.norm((completed - observed_matrix) * mask) / torch.sum(mask)
            losses.append(loss.item())

            # Check convergence
            if iteration > 0 and abs(losses[-1] - losses[-2]) < tol:
                break

        info = {
            'iterations': iteration + 1,
            'final_loss': losses[-1],
            'losses': losses,
            'converged': iteration < max_iter - 1
        }

        return completed, info

    def batched_matrix_completion(
        self,
        observed_matrices: torch.Tensor,
        masks: torch.Tensor,
        rank: int,
        max_iter: int = 100,
        tol: float = 1e-5
    ) -> Tuple[torch.Tensor, list]:
        """
        Complete multiple partially observed matrices in parallel.

        Args:
            observed_matrices: Batch of matrices (batch_size, m, n)
            masks: Batch of masks (batch_size, m, n)
            rank: Target rank for completion
            max_iter: Maximum number of iterations
            tol: Convergence tolerance

        Returns:
            Tuple of (completed_matrices, info_list)
        """
        observed_matrices = observed_matrices.to(self.device)
        masks = masks.to(self.device).float()

        batch_size, m, n = observed_matrices.shape
        rank = min(rank, min(m, n))

        # Initialize
        completed = observed_matrices.clone()

        info_list = []
        for iteration in range(max_iter):
            # Batched low-rank approximation
            low_rank = self.low_rank_approximation(completed, rank)

            # Update unobserved entries for all matrices
            completed = masks * observed_matrices + (1 - masks) * low_rank

            # Check convergence (simplified: check average loss)
            loss = torch.norm((completed - observed_matrices) * masks, dim=(1, 2))
            avg_loss = loss.mean().item()

            if iteration > 0 and abs(avg_loss - info_list[-1]['avg_loss']) < tol:
                break

            info_list.append({'avg_loss': avg_loss, 'iteration': iteration})

        return completed, info_list

    def memory_efficient_svd(
        self,
        matrix: torch.Tensor,
        rank: int,
        chunk_size: int = 1000
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Memory-efficient SVD for large matrices using randomized methods.

        Args:
            matrix: Input matrix (m, n)
            rank: Target rank
            chunk_size: Size of chunks for processing

        Returns:
            Tuple of (U, S, Vh) approximating top-k SVD
        """
        matrix = matrix.to(self.device)
        m, n = matrix.shape

        # Use randomized SVD for memory efficiency
        # Generate random matrix for sketching
        omega = torch.randn(n, rank + 10, device=self.device)

        # Compute Y = A @ Omega
        Y = matrix @ omega

        # Orthogonalize Y
        Q, _ = torch.linalg.qr(Y)

        # Compute B = Q^T @ A
        B = Q.T @ matrix

        # Compute SVD of smaller matrix B
        U_tilde, S, Vh = torch.linalg.svd(B, full_matrices=False)

        # Recover U
        U = Q @ U_tilde

        # Truncate to desired rank
        U = U[:, :rank]
        S = S[:rank]
        Vh = Vh[:rank, :]

        return U, S, Vh

    def memory_efficient_completion(
        self,
        observed_matrix: torch.Tensor,
        mask: torch.Tensor,
        rank: int,
        max_iter: int = 100,
        tol: float = 1e-5,
        use_randomized: bool = True
    ) -> Tuple[torch.Tensor, dict]:
        """
        Memory-efficient matrix completion for large matrices.

        Args:
            observed_matrix: Partially observed matrix (m, n)
            mask: Binary mask (m, n)
            rank: Target rank
            max_iter: Maximum iterations
            tol: Convergence tolerance
            use_randomized: Use randomized SVD for memory efficiency

        Returns:
            Tuple of (completed_matrix, info_dict)
        """
        observed_matrix = observed_matrix.to(self.device)
        mask = mask.to(self.device).float()

        m, n = observed_matrix.shape
        rank = min(rank, min(m, n))

        # Initialize
        completed = observed_matrix.clone()

        losses = []
        for iteration in range(max_iter):
            # Use memory-efficient SVD
            if use_randomized and min(m, n) > 1000:
                U, S, Vh = self.memory_efficient_svd(completed, rank)
                low_rank = U @ torch.diag(S) @ Vh
            else:
                low_rank = self.low_rank_approximation(completed, rank)

            # Update unobserved entries
            completed = mask * observed_matrix + (1 - mask) * low_rank

            # Compute loss
            loss = torch.norm((completed - observed_matrix) * mask) / torch.sum(mask)
            losses.append(loss.item())

            # Check convergence
            if iteration > 0 and abs(losses[-1] - losses[-2]) < tol:
                break

            # Clear cache periodically to manage memory
            if iteration % 10 == 0:
                torch.cuda.empty_cache() if torch.cuda.is_available() else None

        info = {
            'iterations': iteration + 1,
            'final_loss': losses[-1],
            'losses': losses,
            'converged': iteration < max_iter - 1
        }

        return completed, info


class SoftImputeGPU:
    """
    GPU-accelerated Soft-Impute algorithm for matrix completion.

    This implements the Soft-Impute algorithm with nuclear norm regularization
    using GPU acceleration.
    """

    def __init__(self, device: Optional[Union[str, torch.device]] = None):
        """
        Initialize the Soft-Impute GPU module.

        Args:
            device: Device to use for computation
        """
        if device is None:
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        else:
            self.device = torch.device(device)

    def soft_threshold(
        self,
        singular_values: torch.Tensor,
        lambda_param: float
    ) -> torch.Tensor:
        """
        Apply soft-thresholding to singular values.

        Args:
            singular_values: Tensor of singular values
            lambda_param: Regularization parameter

        Returns:
            Thresholded singular values
        """
        return torch.clamp(singular_values - lambda_param, min=0.0)

    def fit(
        self,
        observed_matrix: torch.Tensor,
        mask: torch.Tensor,
        lambda_param: float = 0.1,
        max_iter: int = 100,
        tol: float = 1e-5
    ) -> Tuple[torch.Tensor, dict]:
        """
        Fit the Soft-Impute model to complete the matrix.

        Args:
            observed_matrix: Partially observed matrix (m, n)
            mask: Binary mask (m, n)
            lambda_param: Nuclear norm regularization parameter
            max_iter: Maximum iterations
            tol: Convergence tolerance

        Returns:
            Tuple of (completed_matrix, info_dict)
        """
        observed_matrix = observed_matrix.to(self.device)
        mask = mask.to(self.device).float()

        # Initialize with mean imputation
        mean_val = (observed_matrix * mask).sum() / mask.sum()
        completed = observed_matrix * mask + (1 - mask) * mean_val

        losses = []
        for iteration in range(max_iter):
            # Compute SVD
            U, S, Vh = torch.linalg.svd(completed, full_matrices=False)

            # Apply soft-thresholding
            S_thresh = self.soft_threshold(S, lambda_param)

            # Reconstruct with thresholded singular values
            completed_new = U @ torch.diag(S_thresh) @ Vh

            # Keep observed entries fixed
            completed_new = mask * observed_matrix + (1 - mask) * completed_new

            # Compute change
            change = torch.norm(completed_new - completed) / torch.norm(completed)
            losses.append(change.item())

            completed = completed_new

            # Check convergence
            if change < tol:
                break

        info = {
            'iterations': iteration + 1,
            'final_change': losses[-1] if losses else 0.0,
            'changes': losses,
            'converged': iteration < max_iter - 1
        }

        return completed, info


def create_mask(shape: Tuple[int, int], observed_ratio: float, device: str = 'cuda') -> torch.Tensor:
    """
    Create a random observation mask.

    Args:
        shape: Shape of the mask (m, n)
        observed_ratio: Fraction of entries to observe (0 to 1)
        device: Device to create mask on

    Returns:
        Binary mask tensor
    """
    mask = torch.rand(shape, device=device) < observed_ratio
    return mask.float()


def benchmark_completion(
    matrix_size: Tuple[int, int],
    rank: int,
    observed_ratio: float = 0.3,
    device: str = 'cuda'
) -> dict:
    """
    Benchmark matrix completion performance.

    Args:
        matrix_size: Size of test matrix (m, n)
        rank: True rank of matrix
        observed_ratio: Fraction of observed entries
        device: Device for computation

    Returns:
        Dictionary with benchmark results
    """
    import time

    m, n = matrix_size
    device_obj = torch.device(device if torch.cuda.is_available() else 'cpu')

    # Create ground truth low-rank matrix
    U_true = torch.randn(m, rank, device=device_obj)
    V_true = torch.randn(rank, n, device=device_obj)
    true_matrix = U_true @ V_true

    # Create mask and observed matrix
    mask = create_mask((m, n), observed_ratio, device)
    observed = true_matrix * mask

    # Run completion
    completion = GPUMatrixCompletion(device=device_obj)

    start_time = time.time()
    completed, info = completion.matrix_completion(observed, mask, rank)
    elapsed_time = time.time() - start_time

    # Compute error
    error = torch.norm(completed - true_matrix) / torch.norm(true_matrix)

    results = {
        'elapsed_time': elapsed_time,
        'reconstruction_error': error.item(),
        'iterations': info['iterations'],
        'converged': info['converged']
    }

    return results


if __name__ == '__main__':
    """Example usage and testing."""

    # Check CUDA availability
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f"Using device: {device}")

    # Example 1: Basic matrix completion
    print("\n=== Example 1: Basic Matrix Completion ===")
    m, n, rank = 100, 80, 5
    observed_ratio = 0.3

    # Create test data
    U_true = torch.randn(m, rank, device=device)
    V_true = torch.randn(rank, n, device=device)
    true_matrix = U_true @ V_true

    mask = create_mask((m, n), observed_ratio, device)
    observed = true_matrix * mask

    # Run completion
    completion = GPUMatrixCompletion(device=device)
    completed, info = completion.matrix_completion(observed, mask, rank, max_iter=50)

    error = torch.norm(completed - true_matrix) / torch.norm(true_matrix)
    print(f"Reconstruction error: {error.item():.6f}")
    print(f"Iterations: {info['iterations']}")
    print(f"Converged: {info['converged']}")

    # Example 2: Batched SVD
    print("\n=== Example 2: Batched SVD ===")
    batch_size = 10
    matrices = torch.randn(batch_size, 50, 40, device=device)
    U, S, Vh = completion.batched_svd(matrices, rank=10)
    print(f"U shape: {U.shape}")
    print(f"S shape: {S.shape}")
    print(f"Vh shape: {Vh.shape}")

    # Example 3: Parallel low-rank approximation with different ranks
    print("\n=== Example 3: Parallel Low-Rank Approximation ===")
    ranks = torch.randint(3, 15, (batch_size,), device=device)
    approx = completion.parallel_low_rank_approximation(matrices, ranks)
    print(f"Approximation shape: {approx.shape}")
    print(f"Ranks used: {ranks.cpu().numpy()}")

    # Example 4: Memory-efficient completion
    print("\n=== Example 4: Memory-Efficient Completion ===")
    large_m, large_n = 500, 400
    U_large = torch.randn(large_m, rank, device=device)
    V_large = torch.randn(rank, large_n, device=device)
    large_matrix = U_large @ V_large

    large_mask = create_mask((large_m, large_n), 0.2, device)
    large_observed = large_matrix * large_mask

    completed_large, info_large = completion.memory_efficient_completion(
        large_observed, large_mask, rank, max_iter=30, use_randomized=True
    )

    error_large = torch.norm(completed_large - large_matrix) / torch.norm(large_matrix)
    print(f"Large matrix reconstruction error: {error_large.item():.6f}")
    print(f"Iterations: {info_large['iterations']}")

    # Example 5: Soft-Impute
    print("\n=== Example 5: Soft-Impute Algorithm ===")
    soft_impute = SoftImputeGPU(device=device)
    completed_soft, info_soft = soft_impute.fit(
        observed, mask, lambda_param=0.5, max_iter=50
    )

    error_soft = torch.norm(completed_soft - true_matrix) / torch.norm(true_matrix)
    print(f"Soft-Impute reconstruction error: {error_soft.item():.6f}")
    print(f"Iterations: {info_soft['iterations']}")

    # Example 6: Benchmark
    print("\n=== Example 6: Benchmark ===")
    benchmark_results = benchmark_completion((200, 150), rank=10, observed_ratio=0.25, device=device)
    print(f"Elapsed time: {benchmark_results['elapsed_time']:.4f} seconds")
    print(f"Reconstruction error: {benchmark_results['reconstruction_error']:.6f}")
    print(f"Iterations: {benchmark_results['iterations']}")

    print("\n=== All examples completed successfully ===")


