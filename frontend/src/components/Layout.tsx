import { AppShell, Burger, Group, NavLink, Text, Title } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { IconChartBar, IconChartLine, IconSettings, IconShieldCheck } from '@tabler/icons-react';
import { Link, Outlet, useLocation } from 'react-router-dom';

export function Layout() {
  const [opened, { toggle }] = useDisclosure();
  const location = useLocation();

  return (
    <AppShell
      header={{ height: 60 }}
      navbar={{ width: 240, breakpoint: 'sm', collapsed: { mobile: !opened } }}
      padding="md"
    >
      <AppShell.Header>
        <Group h="100%" px="md" justify="space-between">
          <Group>
            <Burger opened={opened} onClick={toggle} hiddenFrom="sm" size="sm" />
            <Title order={4}>AI Demo App</Title>
          </Group>
          <Text size="sm" c="dimmed">Local playground</Text>
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="md">
        <NavLink
          component={Link}
          to="/"
          label="Dashboard"
          leftSection={<IconChartBar size={16} />}
          active={location.pathname === '/'}
        />
        <NavLink
          component={Link}
          to="/analytics"
          label="Analytics"
          leftSection={<IconChartLine size={16} />}
          active={location.pathname === '/analytics'}
        />
        <NavLink
          component={Link}
          to="/governance"
          label="AI Governance"
          leftSection={<IconShieldCheck size={16} />}
          active={location.pathname === '/governance'}
        />
        <NavLink
          component={Link}
          to="/admin"
          label="Admin / Monitoring"
          leftSection={<IconSettings size={16} />}
          active={location.pathname === '/admin'}
        />
      </AppShell.Navbar>

      <AppShell.Main>
        <Outlet />
      </AppShell.Main>
    </AppShell>
  );
}
