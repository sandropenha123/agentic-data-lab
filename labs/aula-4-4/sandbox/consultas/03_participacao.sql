-- Participação de mercado mensal do suco no Nordeste
SELECT m.mes,
       SUM(v.unidades) * 1.0 / NULLIF(SUM(m.unidades_mercado), 0) AS participacao
FROM vendas v
JOIN mercado m ON m.mes = v.mes AND m.regiao = v.regiao
WHERE v.regiao = 'Nordeste' AND m.categoria = 'suco'
  AND v.mes >= DATE '2025-07-01'
GROUP BY m.mes
ORDER BY m.mes;
