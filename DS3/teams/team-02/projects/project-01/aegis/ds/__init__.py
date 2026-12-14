"""aegis.ds: estructuras de datos implementadas desde cero (sin collections, heapq ni librerias de grafos).
Primitivas del lenguaje permitidas: list, dict, set, array. Ninguna estructura de la tabla de diseno se importa de la biblioteca estandar."""
from .avl import AVLTree
from .graph import Edge, Graph
from .hashtable import HashTable
from .heap import BinaryHeap, PriorityQueue, top_k
from .linked import DNode, DoublyLinkedList
from .lru import LRUCache
from .queue import Queue
from .stack import Stack
from .trie import Trie, normalizar
from .unionfind import UnionFind
from .vector import Vector, top_k_cosine

__all__ = ["AVLTree", "BinaryHeap", "DNode", "DoublyLinkedList", "Edge", "Graph", "HashTable", "LRUCache", "PriorityQueue", "Queue", "Stack", "Trie", "UnionFind", "Vector", "normalizar", "top_k", "top_k_cosine"]
