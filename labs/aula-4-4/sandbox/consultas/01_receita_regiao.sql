-- Receita por região no primeiro trimestre de 2026 (Vale Verde Bebidas, dados fictícios)
SELECT r.regiao,
       p.categoria,
       SUM(v.receita) AS receita
FROM vendas v
JOIN produtos p ON p.id_produto = v.id_produto
JOIN regioes r
WHERE v.mes BETWEEN DATE '2026-01-01' AND DATE '2026-03-01'
GROUP BY r.regiao;
