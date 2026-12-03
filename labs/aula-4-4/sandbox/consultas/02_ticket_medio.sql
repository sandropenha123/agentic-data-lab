-- Ticket médio por cliente ativo
SELECT c.id_cliente,
       SUM(v.receita) / COUNT(v.id_pedido) AS ticket_medio
FROM clientes c
LEFT JOIN vendas v ON v.id_cliente = c.id_cliente
WHERE c.id_cliente NOT IN (SELECT id_cliente FROM clientes_bloqueados)
GROUP BY c.id_cliente
ORDER BY ticket_medio DESC;
