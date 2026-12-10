## Seção 2.1 - Chamados Críticos (Urgência Alta)
Equipamentos inoperantes de colaboradores em operação ativa têm SLA de primeira resposta de 2 horas e SLA de substituição em até 24 horas úteis.

## Seção 2.2 - Chamados Moderados (Urgência Média)
Falhas intermitentes, degradação de bateria ou problemas em monitores secundários possuem SLA de resolução de até 48 horas úteis.

## Seção 2.3 - Chamados Baixos (Urgência Baixa)
Solicitações de troca preventiva de periféricos (mouse, teclado) possuem SLA de até 5 dias úteis, sujeitas à disponibilidade em estoque.

## Seção 2.4 - Horário de Expediente Logístico
O despacho de equipamentos reserva pela logística ocorre de segunda a sexta-feira, das 08h às 17h. Pedidos abertos após as 17h entram na fila do próximo dia útil.

## Seção 2.5 - Pré-requisito para Chamado de Substituição
Nenhum chamado de substituição pode ser aberto se o equipamento já possuir um chamado ativo em andamento (status "em_manutencao") ou se já tiver sido baixado do inventário.