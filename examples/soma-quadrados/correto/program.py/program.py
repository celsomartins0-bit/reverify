"""Soma dos quadrados de 1 a 10."""
def soma_quadrados(n):
    return sum(i * i for i in range(1, n + 1))

if __name__ == "__main__":
    print(soma_quadrados(10))
