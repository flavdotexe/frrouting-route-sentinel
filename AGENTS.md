# Route Sentinel

## Escopo

- Desenvolva o laboratório de engenharia de redes e automação com FRRouting, Docker Compose e Python em etapas educacionais. Implemente apenas o que for pedido na etapa atual.
- Na etapa inicial, inspecione o ambiente em modo somente leitura e proponha um único roteador R1 com `network_mode: none`. Apresente a proposta e aguarde aprovação.
- BGP, OSPF, dashboards, APIs e coletores Python ficam fora da etapa inicial.

## Restrições permanentes

- Não modifique firewall, DNS, sysctl, interfaces ou tabelas de roteamento do host.
- Não interfira em containers ou serviços existentes.
- Nunca use `privileged`, `network_mode: host` ou monte o socket Docker dentro de containers.
- Não instale pacotes no host sem autorização.
- Não anuncie rotas para redes externas e não execute comandos destrutivos.
- Solicite aprovação explícita antes de iniciar containers ou alterar a infraestrutura.

## Desenvolvimento e validação

- Use a imagem oficial do FRRouting com versão explícita. Conceda apenas as capabilities necessárias e documente a finalidade de cada uma.
- Mantenha as configurações do laboratório versionáveis e monte os arquivos de configuração em modo somente leitura quando possível.
- Explique como cada mudança afeta o laboratório. Registre o que foi verificado por inspeção e o que depende de uma execução aprovada.
